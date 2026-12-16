"""Where to verify bundled worksheet values that lack applicable sign-off."""
from __future__ import annotations

from . import tables

# "Product" and "rule" describe how the engine uses a table. They do not
# reliably identify the document or job evidence that can verify a value.
_VERIFICATION_GROUPS = (
    (
        "Cable installation guide and raceway article",
        "Confirm pulling tension, sidewall pressure, jamming and clearance with the cable maker. "
        "Check total bends between pull points in the adopted raceway article.",
        "pulling_limits pull_clearance_minimum_in",
    ),
    (
        "Lubricant data sheet",
        "Confirm friction for the actual cable jacket and raceway with the lubricant maker.",
        "pulling_friction",
    ),
    (
        "Pulling attachment ratings",
        "Confirm the allowable tension for the cable and the exact pulling grip or eye.",
        "pulling_attachment_limits",
    ),
    (
        "Reel and feed setup",
        "Confirm reel drag and how the crew will feed the cable on site.",
        "pull_feed_tension_default pull_feed_by_hand",
    ),
    (
        "Conductor layout",
        "Check the actual outside diameters and bore. Area alone does not establish physical fit.",
        "circle_packing_ratio",
    ),
    (
        "Cable layout and pull route",
        "Confirm actual cable and bore dimensions, cable arrangement and route geometry. "
        "Have the pull study reviewed against the cable maker's method.",
        "pull_alike_and_riders pull_three_with_riders_raise "
        "pull_four_and_up_figures pull_gentle_slope_change_deg pull_slope_change_stretch_ft",
    ),
    (
        "Manufacturer's box and ring data",
        "Confirm how many devices the exact box and ring accept.",
        "box_yokes_max",
    ),
    (
        "Bender shoe and bend radius",
        "Read take-up on the actual shoe and confirm its centerline radius.",
        "emt_bender_takeup_in bend_shoe_heavy_end_factor",
    ),
    (
        "Raceway and support product data",
        "Check dimensions and weights for the actual raceways, couplings, clamps and channel.",
        "conduit_od_in conduit_weight_lb_per_100ft pvc_conduit_weight_lb_per_100ft "
        "pipe_coupling_weight_lb pipe_strap_weight_lb strut_weight_lb_per_ft",
    ),
    (
        "Hanger hardware and layout",
        "Confirm the hardware allowance, actual spans and pipe end locations. "
        "Have the load distribution checked for that layout.",
        "pipe_hardware_allowance hanger_end_of_run_factor "
        "pipe_ends_at_hanger_factor pipe_through_hanger_least_factor",
    ),
    (
        "Threaded rod and anchorage",
        "Check the actual rod's published load rating and the approved anchor and substrate capacity.",
        "threaded_rod_load_lb",
    ),
    (
        "Transformer catalog and listing",
        "Verify the available kVA or K-factor rating for the selected model.",
        "transformer_kva_standard transformer_k_ratings",
    ),
    (
        "Transformer nameplate and test report",
        "Confirm winding arrangement, impedance and tolerances for this unit with the manufacturer. "
        "Have the transformer fault model checked against that data.",
        "transformer_impedance_tolerance typical_transformer_x_r transformer_zero_sequence_ratio "
        "single_phase_half_winding_factors",
    ),
    (
        "Utility fault letter and one-line",
        "Confirm the point of supply, available duty and X/R with the utility. Match the source, voltage, "
        "winding and equipment data to the job one-line before using the study assumptions.",
        "utility_x_r_default fault_utility_floors fault_primary_voltage_rules fault_kva_doubt "
        "fault_letter_doubt fault_impedance_doubt fault_lighting_winding_bound",
    ),
    (
        "Equipment interrupting rating",
        "Check the exact device's nameplate and listing. Confirm applicable test X/R with the manufacturer.",
        "breaker_test_x_r common_interrupting_ratings",
    ),
    (
        "Fault and loading study assumptions",
        "Have the study thresholds reviewed against the equipment ratings, connected loads and job criteria.",
        "fault_check_line one_line_lines",
    ),
    (
        "Motor fault contribution",
        "Confirm the connected motors and have their short-circuit contribution checked using actual motor data.",
        "motor_contribution_multiplier",
    ),
    (
        "Meter records and job loads",
        "Check intervals, gaps and coverage in the original records. Confirm scale, phase balance, power factor, "
        "and new load duty against job measurements and the applicable load-study method.",
        "load_study_continuous_new_load load_study_phase_allowance load_study_scale_check load_study_year "
        "load_study_holes load_study_coarse_raise load_study_power_factor load_study_heavy_ends load_study_bills_season",
    ),
    (
        "Lighting criteria",
        "Confirm maintained light levels with the designer and owner's standard. Check light loss against the "
        "fixture data and the actual space.",
        "lighting_target_fc lighting_llf_bounds",
    ),
    (
        "IEEE 1584-2018",
        "Have the engineer confirm whether the equipment and system fall within the model's scope.",
        "arc_flash_model_range",
    ),
    (
        "IEEE 18 and capacitor data sheet",
        "Check the voltage limit for the selected capacitor against its rating and the applicable standard.",
        "capacitor_overvoltage",
    ),
)
_VERIFICATION_BY_TABLE = {
    name: (source, guidance)
    for source, guidance, names in _VERIFICATION_GROUPS
    for name in names.split()
}


def _guidance(name: str, edition: int, evidence: dict) -> tuple[str, str]:
    if name in _VERIFICATION_BY_TABLE:
        return _VERIFICATION_BY_TABLE[name]
    if name.startswith(("local_", "chicago_")):
        return ("Local adoption and amendments",
                "Confirm the job's edition, permit date and applicable amendments with the local authority.")
    if name not in tables.TABLES:
        return "Missing reference", "Obtain the applicable source for this check before relying on it."
    expected = evidence.get("expected_edition") or edition
    locator_edition = expected if expected in tables.EDITIONS else edition
    entry = tables.edition_entry(name, locator_edition)
    description = entry["believed_to_match"]
    if entry["basis"] == "rule" and not description.startswith("Not a code value"):
        reference = description.split(". ", 1)[0].rstrip(".")
        return "Job code", f"Compare with the applicable edition. NEC {locator_edition} locator: {reference}."
    return "Study reference", f"Confirm the intended source and job applicability. {description}"


def unchecked_lines(names: list[str], edition: int, evidence: dict) -> list[str]:
    """Name each unchecked value with a practical next source to consult."""
    if not names:
        return []
    groups: dict[tuple[str, str], list[str]] = {}
    for name in names:
        groups.setdefault(_guidance(name, edition, evidence.get(name, {})), []).append(name)
    out = ["TABLE VALUES NOT YET CHECKED"]
    for (source, guidance), items in groups.items():
        out.append(f"  - {source}. {guidance} ({', '.join(items)})")
    return out + [""]
