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
        "Fieldcraft estimates cable groupings and rider effects. Check them against the cable maker's method.",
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
        "Klein’s guide supports the listed stub deducts. Read the actual shoe and confirm its gain and radius.",
        "emt_bender_takeup_in bend_shoe_heavy_end_factor",
    ),
    (
        "Raceway and support product data",
        "The EMT and rigid steel reference sizes and weights match Wheatland. Check the actual products and hardware.",
        "conduit_od_in conduit_weight_lb_per_100ft pvc_conduit_weight_lb_per_100ft "
        "pipe_coupling_weight_lb pipe_strap_weight_lb strut_weight_lb_per_ft",
    ),
    (
        "IMC and PVC conduit product data",
        "The IMC outside diameters are believed to match ANSI C80.6 and the PVC ones NEMA TC 2. "
        "Read the outside diameter off the maker's sheet for the pipe on the job.",
        "conduit_od_imc_pvc_in",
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
        "The reference loads are for AAA Figure 400 rod. Verify the rod, anchors and substrate for this installation.",
        "threaded_rod_load_lb",
    ),
    (
        "Transformer catalog and listing",
        "Match the catalog kVA or K-factor to the selected model and voltage.",
        "transformer_kva_standard transformer_k_ratings",
    ),
    (
        "Transformer test report",
        "The study estimates X/R from kVA. Get the actual ratio from the manufacturer. "
        "An estimate can raise or lower the result.",
        "typical_transformer_x_r",
    ),
    (
        "Transformer impedance",
        "The high-current case uses 90% of nameplate impedance. Eaton AN 10367 covers listed "
        "UL 1561 units from 25 kVA. Check this unit’s tolerance and service voltage.",
        "transformer_impedance_tolerance",
    ),
    (
        "Ground fault path",
        "The 0.85 estimate assumes a grounded wye secondary with a delta primary. "
        "Confirm winding, grounding and zero-sequence impedance with the manufacturer.",
        "transformer_zero_sequence_ratio",
    ),
    (
        "Center tap",
        "The study estimates half-winding impedance from the full winding. Confirm the actual winding data.",
        "single_phase_half_winding_factors",
    ),
    (
        "Utility supply",
        "The study assumes a utility X/R of 15. Get the actual value at the point of supply.",
        "utility_x_r_default",
    ),
    (
        "Source and one-line",
        "Fieldcraft checks the inputs for possible entry errors. Match the source, main and feeders "
        "to the one-line and confirm the utility contribution.",
        "fault_utility_floors fault_primary_voltage_rules fault_kva_doubt fault_letter_doubt "
        "fault_impedance_doubt fault_lighting_winding_bound",
    ),
    (
        "Equipment interrupting rating",
        "Compare the marked rating at the system voltage and the device’s test X/R with the study. "
        "The rating list only flags possible entry errors.",
        "breaker_test_x_r common_interrupting_ratings",
    ),
    (
        "Fault duty",
        "Fieldcraft flags duty above 85% of the rating for review. This is a warning threshold.",
        "fault_check_line",
    ),
    (
        "Loading and voltage drop",
        "Fieldcraft flags loading from 80% and voltage drop over 3% and 5%. "
        "Check the actual duty, raceways, design limits and local rules.",
        "one_line_lines",
    ),
    (
        "Running motors",
        "Eaton gives a 4 to 6 times full-load current estimate. Check which motors run together "
        "and their actual short-circuit contributions.",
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
    # EV charging (ev-branch-circuit, ev-service-capacity, ev-fleet-demand). Code values from memory, unverified.
    (
        "EV charging articles of the job's NEC",
        "Check each value in the edition the job is on: 625.40, 625.41, 625.42, 625.43, 625.44, 625.54, 625.22, "
        "and in NEC 2023 also 220.57, 220.70 and 750.30. Ask the city or state for amendments and the utility for "
        "its rules on added load.",
        "ev_continuous_load ev_evse_load_minimum_va ev_adjustable_setting ev_load_management ev_branch_rules",
    ),
    (
        "Large service and feeder disconnects",
        "Check 230.95 and 215.10 (ground-fault protection of equipment) and 240.87 (arc energy reduction) in the "
        "edition the job is on, where a service or feeder device reaches 1000 A or 1200 A.",
        "ev_large_device_rules",
    ),
    (
        "Charger and fleet data",
        "Read the input line off the charger's plate or spec sheet, and the charger maker's efficiency and power "
        "factor for a fleet's energy check.",
        "ev_nameplate_ranges ev_fleet_energy",
    ),
    (
        "Wire sizes the EV tools pick",
        "Not a code value. Fieldcraft picks common sizes, up to 600 kcmil unless the job allows bigger, in parallel "
        "sets where one wire will not do. Check that the gear's lugs take the size and the number of wires.",
        "ev_common_wire_sizes",
    ),
    (
        "Solar and battery connection code values, not yet checked",
        "Believed to match the load-side bus rules and the sections of Articles 705, 706 and 710 named on the "
        "worksheet, NEC 2017 and 2023. 705.12 was renumbered in 2020 and again in 2023. Read each in the job's "
        "printed edition before relying on it.",
        "interconnection_busbar_factors interconnection_code_sections",
    ),
    (
        "Battery storage code values, not yet checked",
        "Believed to match Table 430.7(B) in NEC 2017 and 2023. Read it in the job's printed edition before relying "
        "on it.",
        "ess_code_letter_kva_per_hp",
    ),
    (
        "Battery, inverter and gear data sheets",
        "Fieldcraft's own figures stand in for the battery's usable share, efficiency, power factor, motor start "
        "and drive start when the job does not give them, and name common bus ratings. The battery, inverter and "
        "gear makers' data govern.",
        "ess_backup_defaults ess_common_bus_ratings",
    ),
    (
        "IEEE 18 and capacitor data sheet",
        "Check the voltage limit for the selected capacitor against its rating and the applicable standard.",
        "capacitor_overvoltage",
    ),
    # solar (pv_common.py): code values not yet checked against the printed book, and the pack's own design figures
    (
        "NEC Articles 690 and 705, solar (not yet checked against the printed book)",
        "These solar values are believed to match the code and are not yet signed. Compare each one with Article "
        "690 or 705 in the edition the job uses, and check your city's amendments and the utility's rules.",
        "pv_voltage_temperature_factors pv_max_system_voltage pv_circuit_current_rules pv_source_fuse_rule",
    ),
    (
        "Module and inverter data sheets",
        "Not a code value. Check cell temperature, the module's coefficients and the inverter's maximum continuous "
        "output current on the actual data sheets.",
        "pv_design_figures",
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
    out = ["What to confirm on this job"]
    for (source, guidance), items in groups.items():
        out.append(f"  - {source}. {guidance} ({', '.join(items)})")
    return out + [""]
