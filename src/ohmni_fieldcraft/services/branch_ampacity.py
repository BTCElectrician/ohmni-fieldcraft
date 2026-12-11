"""Edition-specific branch comparison with explicit unresolved requirements."""

import hashlib
import json

from ohmni_fieldcraft.calculations.branch_ampacity import calculate
from ohmni_fieldcraft.contracts.branch_ampacity import BranchAmpacityInput, BranchAmpacityOutput
from ohmni_fieldcraft.documents.electrical import literal, source_reference

SOURCE = "https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2025_NEC_P02_PISubmittals.pdf"


def branch_ampacity(request: BranchAmpacityInput) -> BranchAmpacityOutput:
    values = calculate(request)
    applicable = values["edition_and_ordinary_path_confirmed_by_inputs"]
    record_input = request.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(record_input, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    limits = ["Comparison only: supplied ampacities, factors, load classifications, maximum load, code edition adoption and exceptions are not verified by this tool.",
              "No 310.16 table lookup or 310.15 factor lookup; any base ampacity and factors are supplied and need independent verification. Only the two supplied factors are applied.",
              "Termination temperature limitations, overcurrent protection, conductor size/material/insulation, special loads, local amendments and other applicable provisions remain unresolved.",
              "The user explicitly selects the ordinary path. The 100%-rated assembly and pressure-connector exceptions are not implemented; a request to rely on either, or an unresolved special-load rule, withholds the comparisons.",
              "This is not a code compliance, equipment or installation approval. Qualified technical review and native-host acceptance are pending."]
    record = {"method_id": "branch-ampacity.nec-2023-210-19-a.v1", "input_snapshot": record_input,
              "input_sha256": digest, "method_source": SOURCE,
              "method_source_version": "2023 NEC 210.19(A)(1)-(2); NFPA public input 1823, PDF page 388, reproduces existing text for a proposed change, not the proposed change as adopted law; checked 2026-11-08",
              "edition_and_ordinary_path_confirmed_by_inputs": applicable,
              "precision": "80-digit Decimal HALF_EVEN; numeric output rounded to 12 decimal places HALF_UP; comparisons use unrounded values.",
              "limitations": limits, "engineering_use_approved": False}
    lines = ["# 2023 branch-circuit ampacity comparison", "", "**Study comparison only; this is not a conductor selection or approval.**", "",
             f"- Scenario: {literal(request.scenario_id)}.",
             f"- Candidate conductor: {literal(request.conductor_description)}.",
             f"- Continuous load: {request.continuous_load_a} A; noncontinuous load: {request.noncontinuous_load_a} A; their sum is the supplied maximum load basis.",
             f"- Load source: {source_reference(request.load_source_ref)}.",
             f"- Supplied 310.14 ampacity: {request.supplied_31014_ampacity_a} A.",
             f"- Ampacity source: {source_reference(request.ampacity_source_ref)}.",
             "", "## Comparisons", ""]
    if values["ordinary_31014_load_floor_a"] is None:
        lines.append("- Continuous load was explicitly 0 A; the continuous-load comparison is not applied.")
    else:
        lines.append(f"- Conditional ordinary continuous-load floor = {request.noncontinuous_load_a} + 1.25 × {request.continuous_load_a} = {values['ordinary_31014_load_floor_a']} A.")
        answer = values["supplied_31014_ampacity_below_floor"]
        lines.append(f"- Supplied 310.14 ampacity below that floor: {'withheld' if answer is None else 'yes' if answer else 'no'}.")
    answer = values["adjusted_ampacity_below_requirement"]
    if request.supplied_adjusted_ampacity_a is None:
        lines.append(f"- Adjusted ampacity = supplied {request.adjustment_base_ampacity_a} A × temperature factor {request.temperature_correction_factor} × conductor-count factor {request.conductor_count_adjustment_factor} = {values['adjusted_ampacity_used_a']} A.")
        lines.append(f"- Base and factor source: {source_reference(request.adjustment_factors_source_ref)}")
    else:
        lines.append(f"- Supplied adjusted ampacity: {request.supplied_adjusted_ampacity_a} A.")
    lines.append(f"- Maximum load basis = {request.continuous_load_a} + {request.noncontinuous_load_a} = {values['adjusted_maximum_load_requirement_a']} A.")
    lines.append(f"- Supplied adjusted ampacity below that load: {'withheld' if answer is None else 'yes' if answer else 'no'}.")
    lines += ["", "## Applicability answers", ""]
    for name, value in [("2023 edition adoption confirmed for this job", request.edition_adoption_confirmed),
                        ("these loads form the confirmed maximum load basis", request.load_basis_confirmed),
                        ("continuous load has not already been factored", request.loads_not_already_continuous_factored_confirmed),
                        ("both ampacity values refer to this same conductor", request.same_conductor_confirmed),
                        ("the supplied adjusted basis accounts for required corrections", request.adjustment_scope_confirmed),
                        ("ordinary path selected", request.ordinary_path_selected),
                        ("relying on 100%-rated assembly exception", request.rely_on_100_percent_exception),
                        ("relying on separate pressure-connector exception", request.rely_on_pressure_connector_exception),
                        ("special load rule applies", request.special_load_rule)]:
        lines.append(f"- {name}: {'unknown' if value is None else 'yes' if value else 'no'}.")
    lines += [f"- {'The supplied answers permit this narrow ordinary comparison to be considered for this job.' if applicable else 'Job applicability is not confirmed; verify edition adoption, special rules and any exceptions.'}",
              "", "## Method and limits", "", f"- Method: {record['method_id']}; [NFPA public-input record]({SOURCE}), 2023 NEC 210.19(A).",
              f"- {record['method_source_version']}.",
              f"- {record['precision']}", f"- Input SHA-256: {digest}."]
    lines += [f"- {limit}" for limit in limits]
    return BranchAmpacityOutput(values=values, record=record, markdown="\n".join(lines) + "\n")
