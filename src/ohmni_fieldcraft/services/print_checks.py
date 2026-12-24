"""Run evidence-backed checks using the existing calculators."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from ohmni_fieldcraft.contracts.base import StrictModel
from ohmni_fieldcraft.contracts.circuit_crosscheck import CircuitCrosscheckInput
from ohmni_fieldcraft.contracts.count_gap import CountGapInput
from ohmni_fieldcraft.contracts.electrical import Number
from ohmni_fieldcraft.contracts.match_line import MatchLineInput
from ohmni_fieldcraft.contracts.panel_directory import PanelDirectoryInput
from ohmni_fieldcraft.contracts.panel_reconciliation import PanelReconciliationInput
from ohmni_fieldcraft.contracts.reading_check import ReadingCheckInput
from ohmni_fieldcraft.contracts.results import ResultEnvelope
from ohmni_fieldcraft.services.tools import TOOLS, run

ReviewText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Basis = Literal["printed", "confirmed", "incomplete", "conflict", "unsupported"]
IssueState = Literal["current", "superseded", "unresolved", "missing", "unreadable"]
_UNKNOWN = {"", "?", "-", "unknown", "tbd", "n/a", "unconfirmed", "missing", "conflicting", "unreadable"}


class SheetIssue(StrictModel):
    """The host establishes the governing set. The runner checks citations against it."""

    model_config = ConfigDict(strict=True)

    document: ReviewText
    sheet: ReviewText
    revision: ReviewText
    state: IssueState


class RecordIssue(StrictModel):
    """A named record selected by the host for a study. Selection grants no approval."""

    model_config = ConfigDict(strict=True)

    document: ReviewText
    revision: ReviewText
    state: IssueState


class PrintSource(StrictModel):
    model_config = ConfigDict(strict=True)

    kind: Literal["drawing", "record"] = "drawing"
    document: ReviewText
    sheet: ReviewText | None = None
    revision: ReviewText | None = None
    locator: ReviewText

    def citation(self) -> str:
        parts = [self.document]
        if self.sheet:
            parts.append(self.sheet)
        if self.revision:
            parts.append(f"Rev {self.revision}")
        return ", ".join([*parts, self.locator])


class SecondReading(StrictModel):
    """A host's separate observation. Fieldcraft cannot read or attest to the page."""

    model_config = ConfigDict(strict=True)

    value: str | None = None
    unit: str | None = None
    source: PrintSource | None = None


class PrintCheck(StrictModel):
    model_config = ConfigDict(strict=True)

    label: ReviewText
    calculator: ReviewText
    basis: Basis
    sources: list[PrintSource] = Field(default_factory=list)
    inputs: dict[str, JsonValue] | None = None
    reason: ReviewText | None = None
    recheck: ReviewText | None = None
    second_readings: dict[str, SecondReading] | None = None
    next_action: ReviewText | None = None
    depends_on: list[ReviewText] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_basis_evidence(self):
        if self.basis in ("confirmed", "printed"):
            if not self.sources or self.inputs is None:
                raise ValueError("A calculation needs sources and an explicit calculator input object.")
            if self.reason is not None:
                raise ValueError("Use a held basis to record a reason the check cannot run.")
        elif self.reason is None:
            raise ValueError("A check without a confirmed basis needs a reason it cannot run.")
        return self


class PrintReview(StrictModel):
    model_config = ConfigDict(strict=True)

    checks: Annotated[list[PrintCheck], Field(min_length=1)]
    sheets: list[SheetIssue] = Field(default_factory=list)
    records: list[RecordIssue] | None = None

    @model_validator(mode="after")
    def require_distinct_labels(self):
        if len({check.label.casefold() for check in self.checks}) != len(self.checks):
            raise ValueError("Give each check a distinct label so its result can be identified.")
        earlier: set[str] = set()
        for check in self.checks:
            if len(set(check.depends_on)) != len(check.depends_on):
                raise ValueError("List each prerequisite only once.")
            for label in check.depends_on:
                if label not in earlier:
                    raise ValueError(f"{check.label} must cite an earlier check by its exact label: {label}")
            earlier.add(check.label)
        return self


def _engine_findings(data: dict) -> tuple[list[str], list[str]]:
    basis = data.get("edition_basis", {})
    job_code = basis.get("job_code") or {}
    observation = job_code.get("observation") or {}
    checked_states = {"fail": [], "hold": [], "marginal": []}
    for item in [*data.get("checks", []), *observation.get("checks", [])]:
        state = item["state"]
        if state in checked_states:
            checked_states[state].append(". ".join(filter(None, (item["name"], item.get("detail")))))
    needs_review = [*checked_states["hold"], *checked_states["marginal"]]
    if note := job_code.get("observation_note"):
        needs_review.append(note)
    if basis.get("state") == "hold":
        needs_review = [*(basis.get("reasons") or ["The calculator kept the code conclusion open."]), *needs_review]
    if basis.get("job_code") is not None and not any(
        item.startswith("Overall local code review") for item in needs_review
    ):
        needs_review.insert(0, "Overall local code review remains on hold. Review the remaining requirements with the authority.")
    if tables := data.get("unverified_tables"):
        needs_review.append(f"Verify reference tables before using the comparison: {', '.join(tables)}.")
    return checked_states["fail"], needs_review


# Fieldcraft's typed calculators expose scoped comparisons as named booleans.
# Only these fields carry a comparison result. Approval and assumption flags are excluded.
_LIMIT_EXCEEDED = {
    "adjusted_ampacity_below_requirement": "Adjusted conductor ampacity is below the load requirement",
    "ampacity_below_supplied_requirement": "Allowable conductor ampacity is below the supplied requirement",
    "bus_below_threshold": "Bus rating is below the required minimum",
    "candidate_above_direct_conductor_upper": "Protective device rating exceeds the conductor protection limit",
    "candidate_below_load_minimum": "Protective device rating is below the load minimum",
    "capacity_exceeded": "Transformer load exceeds the candidate capacity",
    "disconnect_below_threshold": "Disconnect rating is below the required minimum",
    "exceeds_established_demand_capacity": "Revised demand exceeds the established capacity limit",
    "exceeds_supplied_endpoint_tension_limit": "Endpoint tension exceeds the supplied limit",
    "exceeds_supplied_limit": "Voltage drop exceeds the supplied limit",
    "exceeds_supplied_pressure_limit": "Sidewall pressure exceeds the supplied limit",
    "exceeds_supplied_tension_limit": "Cable tension exceeds the supplied limit",
    "neutral_adjusted_below_requirement": "Adjusted neutral ampacity is below the required minimum",
    "neutral_base_below_requirement": "Base neutral ampacity is below the required minimum",
    "service_adjusted_below_threshold": "Adjusted service conductor ampacity is below the required minimum",
    "service_base_below_threshold": "Base service conductor ampacity is below the required minimum",
    "supplied_31014_ampacity_below_floor": "Supplied conductor ampacity is below the ordinary branch load minimum",
    "supplied_base_ampacity_below_floor": "Base conductor ampacity is below the ordinary feeder load minimum",
}
_REQUIREMENT_MET = {
    "actual_lighting_meets_strict_minimum_gate": "Actual lighting load is below the already-factored minimum-lighting gate",
    "branch_candidate_at_or_below_supplied_mocp": "Branch protective device rating exceeds the supplied maximum",
    "branch_candidate_meets_supplied_mca": "Branch conductor ampacity is below the supplied minimum circuit ampacity",
    "candidate_meets_required_current": "Conductor ampacity is below the required phase current",
    "candidate_within_direct_current_envelope": "Service device rating falls outside the checked protection limits",
    "candidate_within_strict_envelope": "Feeder device rating falls outside the checked protection limits",
    "equipment_sccr_not_below_available_fault": "Equipment short-circuit current rating is below available fault current",
    "individual_fits_inner_diameter": "Individual conductor does not fit the raceway inner diameter",
    "interrupting_rating_meets_supplied_fault": "Device interrupting rating is below available fault current",
    "interrupting_rating_not_below_available_fault": "Device interrupting rating is below available fault current",
    "sccr_meets_supplied_fault": "Equipment short-circuit current rating is below available fault current",
    "within_supplied_limit": "Raceway fill exceeds the supplied limit",
    "within_supplied_percentage": "Raceway fill exceeds the supplied limit",
}


def _comparison_readings(name: str, values: dict, inputs: dict) -> str:
    if name in {"within_supplied_limit", "within_supplied_percentage"}:
        actual, limit, unit = values.get("fill_percent"), (
            values.get("allowed_fill_percent") or values.get("supplied_fill_percent")
        ), "%"
    elif name == "exceeds_supplied_limit":
        actual, limit, unit = values.get("drop_percent_of_source") or values.get("estimated_drop_percent"), inputs.get("limit_percent"), "%"
    elif name == "candidate_meets_required_current":
        actual, limit, unit = values.get("candidate_limited_ampacity_a"), values.get("required_after_a"), " A"
    elif name == "individual_fits_inner_diameter":
        actual, limit, unit = inputs.get("common_insulated_outer_diameter_in"), inputs.get("raceway_inner_diameter_in"), " in"
    elif name == "actual_lighting_meets_strict_minimum_gate":
        actual, limit, unit = values.get("actual_unfactored_lighting_va"), values.get("minimum_lighting_gate_va"), " VA"
    elif name == "exceeds_established_demand_capacity":
        actual, limit, unit = values.get("demand_after_or_sensitivity_va"), inputs.get("capacity_limit_va"), " VA"
    elif name in {"interrupting_rating_meets_supplied_fault", "sccr_meets_supplied_fault"}:
        branch = inputs.get("branch", {})
        rating = "candidate_interrupting_a" if name == "interrupting_rating_meets_supplied_fault" else "equipment_sccr_a"
        actual, limit, unit = branch.get(rating), branch.get("available_fault_a"), " A"
    elif name in {"interrupting_rating_not_below_available_fault", "equipment_sccr_not_below_available_fault"}:
        rating = "interrupting_rating_a" if name == "interrupting_rating_not_below_available_fault" else "equipment_sccr_a"
        actual, limit, unit = inputs.get(rating), inputs.get("available_fault_current_a"), " A"
    else:
        return ""
    if actual is None or limit is None:
        return ""
    readings = []
    for value in (actual, limit):
        printed = str(value)
        if printed.partition(".")[2].isdecimal():
            printed = printed.rstrip("0").rstrip(".")
        readings.append(printed)
    return f" ({readings[0]}{unit} versus {readings[1]}{unit})"


def _finding_label(values) -> str:
    if not isinstance(values, dict):
        return ""
    return values.get("label") or (f"Phase {values['phase']}" if values.get("phase") else "")


def _typed_findings(values: dict | list, findings: dict[str, list[str]], inputs=None,
                    location: tuple[str, ...] = (), group: str = "check") -> None:
    if isinstance(values, list):
        labels = [_finding_label(row) for row in values]
        for index, (row, label) in enumerate(zip(values, labels, strict=True)):
            row_location = label or f"{group.capitalize()} {index + 1}"
            if label and labels.count(label) > 1:
                row_location += f" (item {index + 1})"
            row_input = inputs[index] if isinstance(inputs, list) and index < len(inputs) else None
            _typed_findings(row, findings, row_input, (*location, row_location))
    elif isinstance(values, dict):
        inputs = inputs if isinstance(inputs, dict) else {}
        disposition = values.get("disposition", "")
        if disposition.startswith(("withheld", "halted")):
            kind = "failed" if disposition == "halted_supplied_limit_exceeded" else "incomplete"
            findings[kind].extend(values.get("reasons") or [disposition.replace("_", " ").capitalize()])
        if values.get("demand_disposition") == "unresolved_or_sensitivity_only":
            findings["incomplete"].extend(values.get("reasons") or ["Demand basis remains open."])
        elif any(row["candidate_meets_required_current"] is None for row in values.get("phase_capacity", [])):
            findings["incomplete"].extend(values.get("reasons") or ["Phase capacity comparison withheld."])
        if (inputs.get("capacity_limit_va") is not None and "exceeds_established_demand_capacity" in values
                and values["exceeds_established_demand_capacity"] is None):
            reason = "Demand capacity comparison withheld. Confirm the applicable capacity limit and its source."
            findings["incomplete"].append(" / ".join((*location, reason)))
        if values.get("limit_state") == "marginal":
            findings["incomplete"].append("Marginal motor-start dip: the quick figure is over the supplied limit and the "
                                          "figure with the motor's current falling is within it. A study with the real X/R decides.")
        if "estimated_load_voltage_v" in values and values["estimated_load_voltage_v"] is None:
            findings["incomplete"].append("Estimated load voltage withheld. Check the drop against the source voltage.")
        for field in ("fault_comparison_reasons", "phase_floor_reasons", "neutral_sizing_reasons"):
            findings["incomplete"].extend(values.get(field, []))
        if values.get("edition_and_ordinary_path_confirmed_by_inputs") is False:
            findings["incomplete"].append("Confirm the edition and ordinary branch-circuit path.")
        if conflicts := values.get("source_conflicts"):
            findings["conflict"].extend(conflicts)
        for name, value in values.items():
            messages = _LIMIT_EXCEEDED if value is True else _REQUIREMENT_MET if value is False else {}
            if message := messages.get(name):
                description = message + _comparison_readings(name, values, inputs)
                findings["failed"].append(" / ".join((*location, description)))
            if isinstance(value, (dict, list)):
                _typed_findings(value, findings, inputs.get(name), location, name.replace("_", " "))


def _assessment(result: ResultEnvelope) -> tuple[str, str | None]:
    if result.status != "completed":
        return result.status, result.explanation or None
    failed, open_items = _engine_findings(result.data)
    findings = {"failed": failed, "conflict": [], "incomplete": open_items}
    values = result.data.get("values", {})
    snapshot = result.data.get("record", {}).get("input_snapshot", {})
    _typed_findings(values, findings, snapshot.get("options") if isinstance(values, list) else snapshot)
    if feeder := result.data.get("feeder_output"):
        _typed_findings(feeder.get("values", {}), findings, feeder.get("record", {}).get("input_snapshot"))
    ordinary_branch = isinstance(values, dict) and "edition_and_ordinary_path_confirmed_by_inputs" in values
    if not ordinary_branch and "edition_adoption_confirmed" in snapshot and snapshot["edition_adoption_confirmed"] is not True:
        open_items.append("Confirm that the edition used applies to this job.")
    branch = snapshot.get("branch")
    if isinstance(branch, dict) and isinstance(values, dict):
        for supplied, comparison, message in (
            ("candidate_interrupting_a", "interrupting_rating_meets_supplied_fault",
             "Provide the sourced maximum available fault current and the actual-voltage interrupting rating."),
            ("equipment_sccr_a", "sccr_meets_supplied_fault",
             "Provide the sourced maximum available fault current and the equipment configuration for the SCCR."),
        ):
            if branch.get(supplied) is not None and values.get(comparison) is None:
                open_items.append(message)
    notes = []
    for state, label in (("failed", "Failed comparisons"), ("conflict", "Conflicting sources"),
                         ("incomplete", "Needs review")):
        if items := findings[state]:
            unique = items if state == "failed" else dict.fromkeys(items)
            details = ". ".join(item.rstrip(".") for item in unique)
            notes.append(f"{label}. {details}.")
    status = next((state for state, items in findings.items() if items), "completed")
    return status, "\n".join(notes) or None


def _source_issue(sources: list[PrintSource], review: PrintReview) -> tuple[str, str] | None:
    """Check each cited issue for this calculation against the supplied lists."""
    issues: dict[tuple[str, str], str] = {}
    for source in sources:
        if source.document.casefold() in _UNKNOWN or source.locator.casefold() in _UNKNOWN:
            return "incomplete", "Identify the document and exact location for each source."
        matches: list[RecordIssue] | list[SheetIssue] | None
        if source.kind == "record":
            if source.sheet is not None:
                return "conflict", "Cite sheet evidence as a drawing with its governing revision."
            name, register = source.document, "record list"
            matches = None if review.records is None else [
                entry for entry in review.records if entry.document.casefold() == name.casefold()
            ]
        else:
            if source.sheet is None or source.sheet.casefold() in _UNKNOWN:
                return "incomplete", f"Identify the sheet in {source.document} or cite a non-drawing record."
            name, register = source.sheet, "sheet list"
            matches = [
                entry for entry in review.sheets if entry.sheet.casefold() == name.casefold()
            ] if review.sheets else None
        revision = (source.revision or "").casefold()
        previous = issues.setdefault((source.kind, name.casefold()), revision)
        # A simple unversioned record may still be cited by document and exact locator.
        if source.kind == "record" and matches is None and source.revision is None and not previous:
            continue
        if revision in _UNKNOWN or not previous:
            return "incomplete", f"Identify the {source.kind} issue or revision of {name} before running this check."
        if previous != revision:
            return "conflict", (
                f"Different revisions of {name} cited for one check. Establish the governing issue "
                "or compare the revisions as separate checks."
            )
        if matches is not None:
            active = [entry for entry in matches if entry.state == "current"]
            if any(entry.state == "unresolved" for entry in matches) or len(active) > 1:
                return "conflict", f"Resolve competing issues of {name} in the {register}."
            if not active or any(entry.state in ("missing", "unreadable") for entry in matches):
                return "incomplete", f"Establish a readable current issue of {name} in the {register}."
            if (active[0].document != source.document or active[0].revision.casefold() != revision
                    or any(entry.state == "superseded" and entry.document == source.document
                           and entry.revision.casefold() == revision for entry in matches)):
                return "conflict", (
                    f"Recheck {name} against {active[0].document}, Rev {active[0].revision}. "
                    f"The cited issue is superseded or differs from the {register}."
                )
    return None


_DROP_UNITS = {
    "source_voltage_v": "V",
    "current_a": "A",
    "one_way_length_ft": "ft",
    "resistance_ohm_per_1000ft": "ohm/1000 ft",
    "reactance_ohm_per_1000ft": "ohm/1000 ft",
    "power_factor_lagging": "ratio",
    "limit_percent": "%",
}
_NUMBER = TypeAdapter(Number)


def _reading_issue(check: PrintCheck) -> tuple[str, str] | None:
    """Compare supplied numeric facts only, without conversions or inferred evidence."""
    if check.calculator != "voltage-drop-given-impedance":
        return "unsupported", "Second readings are supported only for voltage-drop-given-impedance."
    assert check.inputs is not None
    readings = check.second_readings or {}
    required = dict(_DROP_UNITS)
    if check.inputs.get("limit_percent") is None:
        del required["limit_percent"]
    if extra := readings.keys() - required.keys():
        return "conflict", f"No matching numeric input for second readings of {', '.join(sorted(extra))}."
    for name, unit in required.items():
        reading = readings.get(name)
        if not reading or not reading.source or (reading.unit or "").strip().casefold() in _UNKNOWN:
            return "incomplete", f"Supply a second reading of {name} with its unit and exact source."
        source = reading.source
        if any(part is not None and part.casefold() in _UNKNOWN
               for part in (source.document, source.sheet, source.revision, source.locator)):
            return "incomplete", f"Identify the exact source of the second reading of {name}."
        if source not in check.sources:
            return "conflict", f"The second reading of {name} does not match a cited source and locator."
        if reading.unit != unit:
            return "conflict", f"Check the units for {name}. Expected {unit}, second reading uses {reading.unit}."
        try:
            entered = _NUMBER.validate_python(check.inputs.get(name))
            observed = _NUMBER.validate_python(reading.value)
        except ValidationError:
            return "incomplete", f"Supply both readings of {name} as plain decimal strings in {unit}."
        if Decimal(entered) != Decimal(observed):
            return "conflict", (
                f"Recheck {name}. Entered {entered} {unit}, second reading {observed} {unit} "
                f"at {source.citation()}."
            )
    return None


def _embedded_source_issue(check: PrintCheck) -> str | None:
    """Require the transcriptions to come from the issues checked by _source_issue."""
    assert check.inputs is not None
    try:
        if check.calculator in {"reading-check", "circuit-crosscheck", "match-line-count", "panel-directory"}:
            sources = {
                (s.document, s.sheet, s.revision, s.locator)
                for s in check.sources if s.kind == "drawing"
            }
            if check.calculator == "panel-directory":
                for name, src in PanelDirectoryInput.model_validate(check.inputs).citations():
                    if (src.document, src.sheet, src.revision, src.locator) not in sources:
                        return f"{name} needs its exact drawing, sheet, revision and locator in the review."
                return None
            if check.calculator == "match-line-count":
                for mark in MatchLineInput.model_validate(check.inputs).marks:
                    src = mark.source
                    if (src.document, src.sheet, src.revision, src.locator) not in sources:
                        return f"{mark.mark_id} needs the exact drawing and locator in the review."
                return None
            if check.calculator == "circuit-crosscheck":
                study = CircuitCrosscheckInput.model_validate(check.inputs)
                for row in study.plan.entries + study.schedule.entries:
                    src = row.source
                    if (src.document, src.sheet, src.revision, src.locator) not in sources:
                        return f"{row.tag} needs its exact drawing, sheet, revision and locator in the review."
                return None
            pairs = ReadingCheckInput.model_validate(check.inputs).checks
            for pair in pairs:
                for r in (pair.first, pair.second):
                    if r is not None and (
                        r.file, r.sheet, r.revision, f"p. {r.page}, {r.location}"
                    ) not in sources:
                        return (
                            f"{pair.question} Cite each reading in the review with the same file, "
                            "sheet, revision and locator (p. PAGE, LOCATION)."
                        )
        elif check.calculator == "count-gap":
            request = CountGapInput.model_validate(check.inputs)
            citations = {s.citation() for s in check.sources}
            if not {request.takeoff.source, request.estimate.source} <= citations:
                return "Match both count lines to full citations from the review sources."
        elif check.calculator == "panel-reconciliation":
            panels = PanelReconciliationInput.model_validate(check.inputs).panels
            citations = {s.citation() for s in check.sources}
            for panel in panels:
                for row in [*panel.categories, panel.printed_total]:
                    if row.source_ref not in citations:
                        return (
                            f"{panel.panel_id} has a category or total outside the checked sources. "
                            "Match each source_ref to a full review citation."
                        )
    except ValidationError:
        # The normal tool adapter reports the exact field path for malformed input.
        return None
    return None



def _review_check(check: PrintCheck, review: PrintReview, prior: dict[str, str]) -> dict:
    row = check.model_dump(mode="json")
    if "depends_on" not in check.model_fields_set:
        del row["depends_on"]
    if "second_readings" not in check.model_fields_set:
        del row["second_readings"]
    if check.basis not in ("confirmed", "printed"):
        return {**row, "status": check.basis, "result": None}
    blocked = [f"{name} ({prior[name]})" for name in check.depends_on if prior[name] != "completed"]
    if blocked:
        return {**row, "status": "incomplete", "result": None,
                "reason": "Resolve these checks first: " + ", ".join(blocked)}
    if check.basis == "printed" or check.calculator == "panel-directory":
        if not review.sheets or not any(source.kind == "drawing" for source in check.sources):
            return {**row, "status": "incomplete", "result": None,
                    "reason": "Supply the sheet list and cite the drawing used for this printed study."}
        if not check.recheck or check.recheck.casefold() in _UNKNOWN:
            return {**row, "status": "incomplete", "result": None,
                    "reason": "Record how the consequential values and units were checked a second time."}
    assert check.inputs is not None
    if check.calculator == "oracle-panel-rows" or (
        check.calculator == "load-study" and check.inputs.get("csv_path") not in (None, "")
    ):
        return {
            **row, "status": "unsupported", "result": None,
            "reason": "Use the standalone calculator to read source files, then cite that result in the review.",
        }
    if issue := _source_issue(check.sources, review):
        return {**row, "status": issue[0], "result": None, "reason": issue[1]}
    if mismatch := _embedded_source_issue(check):
        return {**row, "status": "conflict", "result": None, "reason": mismatch}
    if "second_readings" in row and (issue := _reading_issue(check)):
        return {**row, "status": issue[0], "result": None, "reason": issue[1]}
    inputs = check.inputs
    tool = TOOLS.get(check.calculator)
    if tool and "source_refs" in tool.input_model.model_fields:
        citations = [source.citation() for source in check.sources]
        if "source_refs" in inputs and inputs["source_refs"] != citations:
            return {
                **row, "status": "conflict", "result": None,
                "reason": (
                    "Worksheet references differ from the review sources in wording or content. "
                    "Recheck each input against the governing issue, correct the sources, then omit "
                    "inputs.source_refs to generate the worksheet citations from those sources."
                ),
            }
        inputs = {**inputs, "source_refs": citations}
        row["inputs"] = inputs
    result = run(check.calculator, inputs)
    status, reason = _assessment(result)
    return {**row, "status": status, "reason": reason, "result": result.model_dump(mode="json")}


def run_review(review: PrintReview) -> dict:
    """Keep each check, its evidence and the calculator's unmodified result together."""
    checks = []
    prior: dict[str, str] = {}
    for check in review.checks:
        result = _review_check(check, review, prior)
        prior[check.label] = result["status"]
        checks.append(result)
    statuses = {check["status"] for check in checks}
    priority = ("failed", "conflict", "incomplete", "unsupported", "invalid_input")
    status = next((state for state in priority if state in statuses), "completed")
    result = {"scope": "engineering_review", "release_authorized": False, "status": status, "checks": checks,
              "sheets": [sheet.model_dump(mode="json") for sheet in review.sheets]}
    if review.records is not None:
        result["records"] = [record.model_dump(mode="json") for record in review.records]
    return result
