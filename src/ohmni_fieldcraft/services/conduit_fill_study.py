"""2023 count category and canonical geometry, with private confirmed percentages and visible holds."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.conduit_fill_study import (
    calculate,
    count_category,
    geometry_groups,
    screen_reasons,
)
from ohmni_fieldcraft.contracts.conduit_fill_study import (
    ConduitFillStudyInput,
    ConduitFillStudyOutput,
)
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def conduit_fill_study(request: ConduitFillStudyInput) -> ConduitFillStudyOutput:
    total = request.ordinary_insulated_count + request.equipment_grounding_count + request.bonding_conductor_count
    category = count_category(total)
    if request.mode == "confirmed_limit_comparison" and not screen_reasons(request, category) and request.supplied_fill_percent is None:
        raise IncompleteInput("supplied_fill_percent", "Use the host to look up the 2023 percentage for the code-selected one/two/over-two count category, identify its source and obtain electrician confirmation; do not infer or reuse another category's limit.", "decimal percent", "%")
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/conduit-fill-study-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [*request.source_refs, request.inventory_source_ref, request.conductor_dimension_source_ref, request.raceway_dimension_source_ref]
    sources += [group.dimension_source_ref for group in request.conductor_groups or []]
    if request.limit_source_ref:
        sources.append(request.limit_source_ref)
    record = CalculationRecord(
        method_id="C01.conduit-fill-study.nec-2023.v2", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=[reference["publisher_access_route"]],
        assumptions=["Explicit ordinary actual-count area study for a complete round raceway, using confirmed round individual insulated conductors with a common OD or separately sourced grouped ODs.",
                     "Total physical entries include ordinary conductors, neutrals/spares, equipment grounds and bonding conductors without duplication; thermal current-carrying count is not substituted.",
                     "Code chooses the one/two/over-two numeric category. Host lookup and electrician confirmation supply that exact 2023 category's percentage and applicable actual dimensions; no source values are embedded.",
                     "The canonical conduit geometry implementation is called unchanged. Governing adoption is a separate user assertion; unknown adoption retains a 2023 study."],
        limitations=["Numerical area study only; no 2023 compliance, maximum permitted conductor count, conductor/raceway selection or installation approval. Qualified technical review and real-user/device acceptance are pending.",
                     "Chapter 9 Table 1 Note 7 maximum-count/round-up treatment is excluded. A numerical comparison outside the supplied percentage does not establish a code violation; permitted-count and compliance remain undetermined.",
                     "Cables, bundled/tied assemblies, elliptical/nonround geometry, nipples, protective sleeves, bare/special conductor bases and other special fill rules are unsupported or withheld when unknown. A conductor assembly is never silently treated as one cable.",
                     "All installed equipment-grounding and bonding entries require inclusion with their applicable actual insulated OD; grouped ordinary/ground/bonding counts reconcile separately to supplied totals. Bare entries remain unsupported.",
                     "This is supplied-OD circle geometry. Approximate private table diameters are not measured product dimensions and are not silently substituted for separately tabulated areas; retain the selected dimension basis and its precision. No area-only or equivalent-diameter inference is performed.",
                     "Source edition/category, selected percentage, dimensions, inventory, applicability screens and confirmations are user assertions; the tool does not verify private source authorization or source values.",
                     "Area ratio and individual-diameter fit do not establish physical packing, pulling feasibility, jamming, bend radius, cable suitability, ampacity, adjustment factors, grounding, listing or any other requirement.",
                     CODE_VALUES_USE],
        precision="Existing canonical conduit geometry uses 40-digit Decimal arithmetic and HALF_EVEN rounding; displayed areas/percentages have 6 decimal places, while supplied-percentage comparisons use unrounded canonical values. This slice bounds dimensions to 6 integer and 6 fractional digits; count is 1-200. Arithmetic precision is not measurement accuracy.",
    )
    category_label = {"one": "one conductor", "two": "two conductors", "over_two": "more than two conductors"}[values.count_category]
    rows = ["# 2023 ordinary conduit area study", "",
            "**Study only. Numerical percentage comparison does not determine code compliance or maximum permitted count.**", "",
            "## Outcome", "", f"- Supplied total physical entries: {values.total_physical_conductor_count}.",
            f"- Numeric category selected by code: {category_label}; source applicability still depends on the answers below."]
    if values.fill_percent is None:
        rows.append("- Complete geometry/reference comparison withheld for unsupported or unknown scope.")
    else:
        rows += [f"- Occupied area: {values.occupied_area_in2} in²; raceway interior area: {values.raceway_area_in2} in².",
                 f"- Calculated fill: {values.fill_percent}%.",
                 f'- Each supplied diameter fits inside the supplied inner diameter: {"yes" if values.individual_fits_inner_diameter else "no"}; this does not determine packing or pull feasibility.']
        if values.within_supplied_percentage is None:
            rows.append("- Category/geometry only: no reference percentage was supplied or compared.")
        else:
            rows.append(f'- Numerically within privately supplied {values.supplied_fill_percent}%: {"yes" if values.within_supplied_percentage else "no"}; 2023 compliance and maximum permitted count remain undetermined.')
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    common_od = request.common_insulated_outer_diameter_in
    diameter = f"{common_od} in" if common_od is not None else "see each group below"
    rows += ["", "## Supplied inputs", "", f"- Scenario: {literal(request.scenario_id)}.",
             f"- Raceway: {literal(request.raceway_description)}; source: {source_reference(request.raceway_dimension_source_ref)}",
             f"- Individual conductors: {literal(request.conductor_description)}; source: {source_reference(request.conductor_dimension_source_ref)}",
             f"- Ordinary insulated entries, including applicable neutrals/spares: {request.ordinary_insulated_count}.",
             f"- Equipment-grounding entries: {request.equipment_grounding_count}; bonding entries: {request.bonding_conductor_count}.",
             f"- Geometry basis: {request.geometry_basis}; common insulated OD: {diameter}.",
             f"- Raceway inner diameter: {request.raceway_inner_diameter_in} in.",
             f"- Inventory source: {source_reference(request.inventory_source_ref)}"]
    for group in request.conductor_groups or []:
        rows += [f"- Group {literal(group.group_id)}: ordinary {group.ordinary_insulated_count}, EGC {group.equipment_grounding_count}, bonding {group.bonding_conductor_count}; insulated OD {group.insulated_outer_diameter_in} in; round-dimension applicability confirmed: {group.round_insulated_dimension_applicability_confirmed}; source: {source_reference(group.dimension_source_ref)}"]
    if request.supplied_fill_percent is not None:
        rows += [f"- Supplied private reference percentage: {request.supplied_fill_percent}%; category: {literal(request.supplied_limit_category)}.",
                 f"- Percentage source: {source_reference(request.limit_source_ref)}"]
    rows += ["", "## Applicability answers", ""]
    for field, value in snapshot.items():
        if isinstance(value, bool) or (value is None and field.endswith(("confirmed", "present", "rounding"))):
            rows.append(f'- {literal(field.replace("_", " "))}: {"unknown" if value is None else "yes" if value else "no"}.')
    rows += ["", "## Calculation and interpretation", "",
             f"- Total physical count: {request.ordinary_insulated_count} + {request.equipment_grounding_count} + {request.bonding_conductor_count} = {total}."]
    if values.fill_percent is not None:
        expression = " + ".join(f"{count} × ({diameter} / {request.raceway_inner_diameter_in})²" for count, diameter in geometry_groups(request))
        expression = f"({expression})" if len(geometry_groups(request)) > 1 else expression
        rows += [f"- Shared canonical geometry: fill percentage = {expression} × 100 ≈ {values.fill_percent}%.",
                 "- This is an actual-count area comparison. No maximum-count division, Note 7 round-up or compliance grade was calculated."]
    rows += ["", "## Method, source identity and precision", "", f"- Method: {literal(record.method_id)}; reference: {literal(record.reference_version)}.",
             "- Original source: 2023 NEC Chapter 9 Table 1 and Notes (1)–(10), printed 70-715 / PDF 718; no source values or protected table rows are shipped.",
             f"- Publisher access route: {source_reference(record.method_sources[0])}",
             f"- Input SHA-256: {record.input_sha256}.", f"- Reference SHA-256: {record.reference_sha256}.",
             f"- Inspected original source PDF SHA-256: {reference['source_pdf_sha256']}.", f"- {literal(record.precision)}", "", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""] + [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Supplied source notes to verify", ""] + [f"- {source_reference(source)}" for source in record.source_refs]
    return ConduitFillStudyOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
