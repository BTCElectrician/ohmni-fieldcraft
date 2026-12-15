"""The calculators an agent can run: one table and one validated call path."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from ohmni_calc.meter_csv import MeterCsvCapture
from ohmni_fieldcraft.contracts.branch_ampacity import BranchAmpacityInput, BranchAmpacityOutput
from ohmni_fieldcraft.contracts.cable_bend import CableBendInput, CableBendOutput
from ohmni_fieldcraft.contracts.cable_incline import CableInclineInput, CableInclineOutput
from ohmni_fieldcraft.contracts.cable_pull import CablePullInput, CablePullOutput
from ohmni_fieldcraft.contracts.cable_route import CableRouteInput, CableRouteOutput
from ohmni_fieldcraft.contracts.cable_sidewall import CableSidewallInput, CableSidewallOutput
from ohmni_fieldcraft.contracts.circuit_crosscheck import (
    CircuitCrosscheckInput,
    CircuitCrosscheckOutput,
)
from ohmni_fieldcraft.contracts.commercial_addition import (
    CommercialAdditionInput,
    CommercialAdditionOutput,
)
from ohmni_fieldcraft.contracts.commercial_feeder import (
    CommercialFeederInput,
    CommercialFeederOutput,
)
from ohmni_fieldcraft.contracts.commercial_service import (
    CommercialServiceInput,
    CommercialServiceOutput,
)
from ohmni_fieldcraft.contracts.commercial_unbalanced import (
    CommercialUnbalancedInput,
    CommercialUnbalancedOutput,
)
from ohmni_fieldcraft.contracts.conductor_options import (
    ConductorOptionsInput,
    ConductorOptionsOutput,
)
from ohmni_fieldcraft.contracts.conduit_fill_study import (
    ConduitFillStudyInput,
    ConduitFillStudyOutput,
)
from ohmni_fieldcraft.contracts.count_gap import CountGapInput, CountGapOutput
from ohmni_fieldcraft.contracts.electrical import (
    PowerOutput,
    PowerRequest,
    TransformerInput,
    TransformerOutput,
)
from ohmni_fieldcraft.contracts.engine import EngineOutput, EngineRequest
from ohmni_fieldcraft.contracts.feeder_ampacity import FeederAmpacityInput, FeederAmpacityOutput
from ohmni_fieldcraft.contracts.feeder_protection import (
    FeederProtectionInput,
    FeederProtectionOutput,
)
from ohmni_fieldcraft.contracts.lighting_load import LightingLoadInput, LightingLoadOutput
from ohmni_fieldcraft.contracts.load_schedule import LoadScheduleInput, LoadScheduleOutput
from ohmni_fieldcraft.contracts.match_line import MatchLineInput, MatchLineOutput
from ohmni_fieldcraft.contracts.motor_start import MotorStartInput, MotorStartOutput
from ohmni_fieldcraft.contracts.oracle_panel_rows import OraclePanelRowsInput, OraclePanelRowsOutput
from ohmni_fieldcraft.contracts.panel_directory import PanelDirectoryInput, PanelDirectoryOutput
from ohmni_fieldcraft.contracts.panel_reconciliation import (
    PanelReconciliationInput,
    PanelReconciliationOutput,
)
from ohmni_fieldcraft.contracts.reading_check import ReadingCheckInput, ReadingCheckOutput
from ohmni_fieldcraft.contracts.receptacle_demand import (
    ReceptacleDemandInput,
    ReceptacleDemandOutput,
)
from ohmni_fieldcraft.contracts.results import (
    IncompleteInput,
    Question,
    ResultEnvelope,
    error_result,
)
from ohmni_fieldcraft.contracts.service_protection import (
    ServiceProtectionInput,
    ServiceProtectionOutput,
)
from ohmni_fieldcraft.contracts.visual import (
    ConduitVisualInput,
    RollingVisualInput,
    VisualOutput,
)
from ohmni_fieldcraft.contracts.voltage_drop import VoltageDropInput, VoltageDropOutput
from ohmni_fieldcraft.services.branch_ampacity import branch_ampacity
from ohmni_fieldcraft.services.cable_bend import cable_bend
from ohmni_fieldcraft.services.cable_incline import cable_incline
from ohmni_fieldcraft.services.cable_pull import cable_pull
from ohmni_fieldcraft.services.cable_route import cable_route
from ohmni_fieldcraft.services.cable_sidewall import cable_sidewall
from ohmni_fieldcraft.services.circuit_crosscheck import circuit_crosscheck
from ohmni_fieldcraft.services.commercial_addition import commercial_addition
from ohmni_fieldcraft.services.commercial_feeder import commercial_feeder
from ohmni_fieldcraft.services.commercial_service import commercial_service
from ohmni_fieldcraft.services.commercial_unbalanced import commercial_unbalanced
from ohmni_fieldcraft.services.conductor_options import conductor_options
from ohmni_fieldcraft.services.conduit_fill_study import conduit_fill_study
from ohmni_fieldcraft.services.count_gap import count_gap
from ohmni_fieldcraft.services.electrical import electrical_power, transformer_capacity
from ohmni_fieldcraft.services.engine import (
    engine_example,
    engine_handler,
    engine_names,
    engine_skill,
    engine_summary,
)
from ohmni_fieldcraft.services.feeder_ampacity import feeder_ampacity
from ohmni_fieldcraft.services.feeder_protection import feeder_protection
from ohmni_fieldcraft.services.lighting_load import lighting_load
from ohmni_fieldcraft.services.load_schedule import load_schedule
from ohmni_fieldcraft.services.match_line import match_line
from ohmni_fieldcraft.services.motor_start import motor_start
from ohmni_fieldcraft.services.oracle_panel_rows import oracle_panel_rows
from ohmni_fieldcraft.services.panel_directory import panel_directory
from ohmni_fieldcraft.services.panel_reconciliation import panel_reconciliation
from ohmni_fieldcraft.services.quantities import (
    ConcreteVolumeInput,
    ConcreteVolumeOutput,
    UnitConvertInput,
    UnitConvertOutput,
    concrete_volume,
    unit_convert,
)
from ohmni_fieldcraft.services.reading_check import reading_check
from ohmni_fieldcraft.services.receptacle_demand import receptacle_demand
from ohmni_fieldcraft.services.service_protection import service_protection
from ohmni_fieldcraft.services.visual import conduit_visual, rolling_visual
from ohmni_fieldcraft.services.voltage_drop import voltage_drop


@dataclass(frozen=True)
class Tool:
    summary: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    handler: Callable
    example: dict[str, Any]
    skill: str | None = None

    @property
    def supports_paired_save(self) -> bool:
        fields = self.output_model.model_fields
        return 'markdown' in fields and bool({'record', 'receipt'} & fields.keys())

    def describe(self, name: str) -> dict[str, Any]:
        described = {"name": name, "summary": self.summary, "example": self.example,
                     "input_schema": self.input_model.model_json_schema()}
        if self.skill:
            described["ask_from"] = self.skill
            described["engine"] = ("ohmni_calc: the engine checks every key and refuses misspelled or unused ones. "
                                   "Ask what its skill file lists, read the facts back, then run it.")
        return described


TOOLS: dict[str, Tool] = {
    "commercial-addition": Tool(
        "Incremental commercial motor/drive load alternatives and separate branch constraints.",
        CommercialAdditionInput, CommercialAdditionOutput, commercial_addition,
        {'scenario_id': 'authored-commercial-motor-addition', 'addition_is_three_wire_no_neutral_confirmed': True, 'connection_source_ref': 'Invented three-wire balanced motor connection', 'alternatives': [{'label': 'Independently established ordinary motor group', 'source_ref': 'Invented currents, software exercise only', 'added_connected_va': '12000', 'connected_basis_applicable_at_all_boundaries_confirmed': True, 'boundaries': [{'label': 'Invented feeder', 'voltage_ll_v': '400', 'source_ref': 'Invented400V complete feeder basis', 'baseline_connected_va': '50000', 'baseline_demand_va': '60000', 'baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed': True, 'delta_method': 'ordinary_motor_group', 'motor_group': {'existing_rating_current_a': ['20', '10'], 'added_rating_current_a': ['30'], 'source_ref': 'Invented independently established applicable motor ratings', 'ordinary_43024_same_voltage_balanced_group_confirmed': True, 'complete_group_currents_and_4306_or_430122d_basis_confirmed': True, 'bypass_factory_combination_special_duty_or_demand_exception_present': False}, 'capacity_limit_va': '80000', 'capacity_source_ref': 'Invented separately established permissible demand ceiling; not bus/breaker capacity', 'capacity_is_independently_established_permissible_demand_confirmed': True}]}]},
    ),
    "service-protection-2023": Tool(
        "Sourced direct commercial service protection and fault-rating comparisons.",
        ServiceProtectionInput, ServiceProtectionOutput, service_protection,
        {'scenario_id': 'authored-nonoffice-three-phase-service-protection', 'system': 'three_phase', 'nominal_voltage_v': '208', 'voltage_source_ref': 'Authored208Y/120V practice system; not a real job', 'phase_conductors': [{'phase_id': 'L1', 'required_device_minimum_a': '70', 'service_requirement_source_ref': 'Authored L1 independent service-specific established minimum70A, not merely feeder requirement; no real site or code table data', 'service_specific_load_and_minimum_confirmed': True, 'conductor_base_ampacity_a': '100', 'conductor_adjusted_ampacity_a': '80', 'actual_conductor_source_ref': 'Invented independently confirmed L1 actual conductor base/terminal100A adjusted80A; no actual conductor size/table value asserted', 'actual_conductor_terminal_and_adjustment_basis_confirmed': True}, {'phase_id': 'L2', 'required_device_minimum_a': '55', 'service_requirement_source_ref': 'Authored L2 independent service-specific established minimum55A, not merely feeder requirement; no real site or code table data', 'service_specific_load_and_minimum_confirmed': True, 'conductor_base_ampacity_a': '100', 'conductor_adjusted_ampacity_a': '90', 'actual_conductor_source_ref': 'Invented independently confirmed L2 actual conductor base/terminal100A adjusted90A; no actual conductor size/table value asserted', 'actual_conductor_terminal_and_adjustment_basis_confirmed': True}, {'phase_id': 'L3', 'required_device_minimum_a': '60', 'service_requirement_source_ref': 'Authored L3 independent service-specific established minimum60A, not merely feeder requirement; no real site or code table data', 'service_specific_load_and_minimum_confirmed': True, 'conductor_base_ampacity_a': '100', 'conductor_adjusted_ampacity_a': '85', 'actual_conductor_source_ref': 'Invented independently confirmed L3 actual conductor base/terminal100A adjusted85A; no actual conductor size/table value asserted', 'actual_conductor_terminal_and_adjustment_basis_confirmed': True}], 'candidate_kind': 'fixed_trip_breaker', 'candidate_rating_a': '70', 'candidate_rating_source_ref': 'Authored70A candidate; simulated private product/standard confirmation, no actual device selection', 'actual_device_standard_rating_voltage_poles_and_listing_confirmed': True, 'equipment_maximum_ocpd_a': '90', 'equipment_protection_limit_source_ref': 'Invented90A equipment maximum protective limit independently established for this exercise; not bus rating', 'actual_equipment_protection_limit_confirmed': True, 'original_2023_rule_and_no_exception_applicability_source_ref': 'Authored independent original230.90(A) direct/no-exception applicability confirmation; simulation only', 'original_23090a_direct_path_independently_confirmed': True, 'single_service_ocpd_in_series_with_each_ungrounded_conductor_confirmed': True, 'installation_location_access_and_manufacturer_constraints_source_ref': 'Authored single common-trip ordinary service device at conductor termination with independently simulated listing/location/access/GFPE applicability review; no field verification', 'installation_constraints_independently_confirmed': True, 'special_loads_multiple_disconnects_parallel_or_exception_reliance_present': False, 'adjustable_setting_series_rating_or_current_limiting_credit_requested': False, 'available_fault_current_a': '18000', 'available_fault_source_ref': 'Invented complete actual-terminal fault-current study18kA; NOT transformer-only estimate', 'available_fault_at_device_and_equipment_line_terminals_confirmed': True, 'available_fault_complete_maximum_study_confirmed': True, 'interrupting_rating_a': '22000', 'interrupting_rating_source_ref': 'Invented actual208V device22kA fully rated interrupting capability, no series combination', 'interrupting_rating_at_actual_voltage_and_application_confirmed': True, 'equipment_sccr_a': '25000', 'equipment_sccr_source_ref': 'Invented actual208V assembly25kA SCCR independently confirmed; not its ampere bus rating', 'equipment_sccr_at_actual_voltage_and_configuration_confirmed': True, 'edition_adoption_confirmed': None},
    ),
    "commercial-unbalanced-2023": Tool(
        "Commercial wye phase-current and source-confirmed neutral candidate study.",
        CommercialUnbalancedInput, CommercialUnbalancedOutput, commercial_unbalanced,
        {'scenario_id': 'fictional-retail-workshop', 'system': 'three_phase_four_wire_wye', 'phase_sequence': 'ABC', 'line_to_line_voltage_v': '208', 'line_to_neutral_voltage_v': '120', 'voltage_source_ref': 'Invented service nameplate and topology for software exercise', 'topology_phase_sequence_and_voltages_confirmed': True, 'all_served_loads_and_demands_accounted_for_confirmed': True, 'source_loads_are_simultaneous_design_basis_confirmed': True, 'other_unmodeled_or_special_loads_present': False, 'phase_harmonic_allowance_a': {'A': '2', 'B': '2', 'C': '2'}, 'phase_harmonic_allowance_source_ref': 'Invented independently established per-phase RMS bounds for this exercise', 'phase_harmonic_allowance_and_scope_confirmed': True, 'loads': [{'label': 'retail lighting', 'category': 'lighting', 'connection': 'A-N', 'apparent_va': '6000', 'power_factor': '0.8', 'reactive_direction': 'lagging', 'classification': 'continuous', 'source_ref': 'Invented lighting load', 'demand_basis_source_ref': 'Invented independently established demand', 'demand_already_established_confirmed': True, 'not_continuous_factored_confirmed': True, 'connection_and_power_factor_confirmed': True, 'power_factor_is_fundamental_displacement_confirmed': True}, {'label': 'workshop receptacles', 'category': 'receptacles', 'connection': 'B-N', 'apparent_va': '3600', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source_ref': 'Invented receptacle load', 'demand_basis_source_ref': 'Invented independently established demand', 'demand_already_established_confirmed': True, 'not_continuous_factored_confirmed': True, 'connection_and_power_factor_confirmed': True, 'power_factor_is_fundamental_displacement_confirmed': True}, {'label': 'listed shop heater', 'category': 'equipment', 'connection': 'C-A', 'apparent_va': '4160', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source_ref': 'Invented equipment load', 'demand_basis_source_ref': 'Invented independently established demand', 'demand_already_established_confirmed': True, 'not_continuous_factored_confirmed': True, 'connection_and_power_factor_confirmed': True, 'power_factor_is_fundamental_displacement_confirmed': True}], 'neutral_candidate': {'candidate_label': 'invented conductor', 'source_ref': 'Invented candidate', 'code_minimum_required_a': '60', 'code_minimum_source_ref': 'Invented independently established applicable neutral minimum', 'code_minimum_including_all_applicable_requirements_confirmed': True, 'harmonic_allowance_a': '10', 'harmonic_source_ref': 'Invented conservative neutral harmonic bound', 'harmonic_allowance_and_method_confirmed': True, 'base_ampacity_a': '125', 'adjustment_base_ampacity_a': '160', 'temperature_factor': '0.96', 'conductor_count_factor': '0.8', 'ampacity_and_factors_source_ref': 'Invented base 125 A, adjustment base 160 A and factors, not table data', 'neutral_count_and_corrections_confirmed': True, 'terminal_rating_and_other_minimums_confirmed': True}, 'source_refs': ['All values invented for software exercise, not a real commercial job']},
    ),
    "feeder-protection-2023": Tool(
        "Bounded ordinary feeder protective-device current envelope with privately sourced rating.",
        FeederProtectionInput, FeederProtectionOutput, feeder_protection,
        {'scenario_id': 'invented-ordinary-feeder-protection', 'feeder_basis': {'scenario_id': 'fictional-2023-ordinary-feeder', 'conductor_description': 'Fictional single ungrounded feeder candidate; no wire-size or product assertion', 'system': 'ac', 'nominal_voltage_v': '480', 'feeder_conductor_role': 'ungrounded', 'continuous_load_a': '10', 'noncontinuous_load_a': '20', 'supplied_31014_ampacity_a': '70', 'supplied_adjusted_ampacity_a': '55', 'load_source_ref': 'Authored unfactored continuous10A/noncontinuous20A at supplied voltage', 'ampacity_source_ref': 'Invented same-copper-conductor base70A and adjusted55A, NOT table values', 'article220_calculation_source_ref': 'Authored externally supplied Article 220 calculation basis for practice; no demand table values asserted', 'load_basis_confirmed': True, 'same_conductor_confirmed': True, 'adjustment_scope_confirmed': True, 'edition_adoption_confirmed': None, 'ordinary_path_selected': True, 'rely_on_100_percent_exception': False, 'rely_on_pressure_connector_exception': False, 'rely_on_grounded_conductor_exception': False, 'special_load_rule': False, 'article220_calculated_loads_confirmed': True, 'loads_not_already_continuous_factored_confirmed': True, 'parallel_conductors_present': False, 'service_conductor_minimum_2152C_applies': False}, 'candidate_device_kind': 'fixed_trip_inverse_time_breaker', 'candidate_rating_a': '53', 'candidate_device_rating_source_ref': 'Invented53A synthetic fixedtrip breaker for numeric practice, NOT an actual standard rating or product', 'selected_2406a_standard_rating_source_ref': 'Invented non-table candidate value; no source rating lookup embedded', 'candidate_device_and_standard_rating_confirmed': True, 'voltage_poles_listing_application_source_ref': 'Authored simulated voltage/poles/ordinary inverse-time listing applicability, not actual equipment review', 'voltage_poles_and_ordinary_inverse_time_application_confirmed': True, 'interrupting_shortcircuit_assessment_source_ref': 'Authored external fault/interrupting assessment for synthetic fixture, NOT actual qualified review or performance verification', 'interrupting_and_shortcircuit_applicability_independently_confirmed': True, 'copper_8awg_or_larger_not_2404d_confirmed': True, 'direct_no_next_size_path_selected': True, 'next_size_2404b_reliance_requested': False, 'adjustable_trip_or_nonstandard_device_present': False, 'service_or_grounded_conductor_protection_requested': False, 'power_loss_hazard_or_emergency_special_scope_present': False, 'tap_secondary_cord_fixture_or_other_2403_2404_special_application_present': False, 'edition_adoption_confirmed': None},
    ),
    "commercial-service-2023": Tool(
        "Bounded commercial office service load and capacity comparisons; not installation approval.",
        CommercialServiceInput, CommercialServiceOutput, commercial_service,
        {'scenario_id': 'invented-whole-office-service', 'established_office_loads': {'scenario_id': 'invented-exclusive-office-feeder', 'voltage_v': '240', 'voltage_and_same_single_phase_ac_scope_source_ref': 'Invented240V same single-phase scope for all loads', 'same_single_phase_ac_voltage_scope_confirmed': True, 'all_served_lighting_receptacles_and_other_loads_accounted_for_confirmed': True, 'lighting_and_receptacles_same_whole_office_scope_confirmed': True, 'served_load_inventory': [{'category': 'hvac', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'motors', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'space_heating', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'water_heating', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'commercial_kitchen', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'evse', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'sign_show_window_track', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'other_ordinary_equipment', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}], 'other_ordinary_loads': [], 'minimum_lighting': {'reference_edition': '2023', 'occupancy_family': 'office_type', 'demand_basis': 'entire_component_single_factor', 'supplied_demand_category': 'all_other_occupancies', 'scenario_id': 'fictional-office-lighting-minimum', 'occupancy_description': 'Authored office-type minimum-component study; not a real building', 'floor_area_ft2': '1000', 'supplied_unit_load_va_per_ft2': '2.7', 'supplied_demand_percent': '87', 'floor_area_source_ref': 'Invented gross floor area for arithmetic only', 'unit_load_source_ref': 'Invented 2.7 VA/ft2 representing an already-factored source-style rate; NOT an actual 2023 table value', 'demand_source_ref': 'Invented 87 percent for arithmetic plumbing; NOT an actual 2023 all-others demand value', 'ordinary_table_path_selected': True, 'office_classification_confirmed': True, 'floor_area_2205C_basis_confirmed': True, 'source_values_and_footnotes_confirmed': True, 'whole_component_all_other_demand_category_confirmed': True, 'general_lighting_minimum_component_only_confirmed': True, 'mixed_or_other_occupancy_present': False, 'energy_code_alternative_requested': False, 'tiered_or_exceptional_demand_requested': False, 'show_window_track_or_special_load_included': False, 'actual_connected_load_aggregation_requested': False, 'apply_additional_continuous_multiplier': False, 'edition_adoption_confirmed': None}, 'office_receptacles': {'scenario_id': 'invented-receptacle-component', 'edition': '2023', 'connected_load_basis': '220.14(I)', 'connected_load_source_ref': 'Authored inventory of 50 ordinary single/duplex device yokes, not 50 individual sockets. Simulated basis confirmation only.', 'supplied_breakpoint_va': '7300', 'supplied_first_band_percent': '91', 'supplied_remainder_percent': '47', 'breakpoint_source_ref': 'Invented non-table breakpoint for software practice only', 'first_factor_source_ref': 'Invented non-table first factor for software practice only', 'remainder_factor_source_ref': 'Invented non-table remainder factor for software practice only', 'noncontinuous_classification_source_ref': 'Authored simulated independent classification; not inferred from outlet type', 'ordinary_table_220_47_path_selected': True, 'edition_adoption_confirmed': None, 'feeder_service_component_only_confirmed': True, 'connected_basis_independently_established_confirmed': True, 'supplied_2023_values_and_applicability_confirmed': True, 'noncontinuous_load_independently_confirmed': True, 'loads_not_previously_demand_factored_confirmed': True, 'loads_not_already_continuous_factored_confirmed': True, 'dwelling_or_hotel_guest_scope_present': False, 'office_building_scope_present': True, 'continuous_or_mixed_classification_present': False, 'specific_equipment_or_other_special_loads_present': False, 'alternative_table_or_other_demand_treatment_requested': False, 'other_unmodeled_requirements_present': False, 'connected_load_mode': 'ordinary_yoke_count', 'ordinary_single_duplex_yoke_count': 48, 'supplied_va_per_yoke': '137', 'per_yoke_value_source_ref': 'Invented 137 VA/yoke, non-reference practice value only', 'ordinary_single_duplex_inventory_confirmed': True, 'supplied_per_yoke_2023_value_and_applicability_confirmed': True, 'special_or_multi_receptacle_equipment_present': False, 'fixed_multioutlet_assemblies_present': False, 'occupancy_path': 'office_22043', 'office_floor_area_ft2': '1000', 'supplied_office_floor_va_per_ft2': '1.7', 'office_floor_area_source_ref': 'Invented whole office building 5000 ft2 gross area; authored scope, no real job', 'office_floor_unit_source_ref': 'Invented 1.7 VA/ft2 office floor rate, NOT a code source value', 'whole_office_building_inventory_and_area_confirmed': True, 'office_gross_floor_area_2205c_basis_confirmed': True, 'supplied_office_2023_floor_rate_applicability_confirmed': True, 'office_floor_not_previously_factored_confirmed': True, 'mixed_occupancy_or_partial_office_scope_present': False}, 'actual_lighting_current_a': '15', 'actual_lighting_classification': 'continuous', 'actual_driver_luminaire_current_and_classification_source_ref': 'Invented complete luminaire/driver nameplate sum15A at240V, separately authored continuous classification, not breaker capacity', 'all_actual_luminaires_and_drivers_accounted_for_confirmed': True, 'actual_lighting_current_not_continuous_factored_confirmed': True, 'receptacle_component_as_noncontinuous_maximum_load_confirmed': True, 'receptacle_maximum_load_and_classification_source_ref': 'Authored independent Article220/215 maximum-load applicability and noncontinuous classification; no further demand or continuous factor', 'feeder': {'scenario_id': 'fictional-2023-ordinary-feeder', 'conductor_description': 'Fictional single ungrounded feeder candidate; no wire-size or product assertion', 'system': 'ac', 'nominal_voltage_v': '240', 'feeder_conductor_role': 'ungrounded', 'continuous_load_a': '15', 'noncontinuous_load_a': '24.934', 'supplied_31014_ampacity_a': '50', 'supplied_adjusted_ampacity_a': '45', 'load_source_ref': 'Authored fictional per-conductor calculated continuous/noncontinuous current split', 'ampacity_source_ref': 'Invented candidate ampacity bases; not table values or a wire selection', 'article220_calculation_source_ref': 'Authored externally supplied Article 220 calculation basis for practice; no demand table values asserted', 'load_basis_confirmed': True, 'same_conductor_confirmed': True, 'adjustment_scope_confirmed': True, 'edition_adoption_confirmed': None, 'ordinary_path_selected': True, 'rely_on_100_percent_exception': False, 'rely_on_pressure_connector_exception': False, 'rely_on_grounded_conductor_exception': False, 'special_load_rule': False, 'article220_calculated_loads_confirmed': True, 'loads_not_already_continuous_factored_confirmed': True, 'parallel_conductors_present': False, 'service_conductor_minimum_2152C_applies': False}, 'actual_driver_ratings_and_classification_confirmed': True}, 'whole_service_inventory': [{'category': 'hvac', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: hvac not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'motors', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: motors not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'space_heating', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: space_heating not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'water_heating', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: water_heating not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'commercial_kitchen', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: commercial_kitchen not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'evse', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: evse not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'sign_show_window_track', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: sign_show_window_track not served by THIS service; no real site data', 'other_load_ids': []}, {'category': 'other_ordinary_equipment', 'status': 'not_served', 'source_ref': 'Independent authored whole-service inventory: other_ordinary_equipment not served by THIS service; no real site data', 'other_load_ids': []}], 'whole_service_inventory_source_ref': 'Authored independent WHOLE SERVICE inventory; every status separately confirmed, not inferred from feeder scope', 'whole_service_inventory_and_classified_load_basis_confirmed': True, 'one_same_voltage_single_phase_ac_office_service_confirmed': True, 'service_category': 'all_others_23079d', 'branch_circuit_count': 4, 'non_dwelling_more_than_two_circuits_category_confirmed': True, 'supplied_23079d_minimum_a': '64', 'service_minimum_source_ref': 'Invented64A minimum for testing; NOT a source/code minimum', 'selected_2023_service_minimum_confirmed': True, 'supplied_service_conductor_base_ampacity_a': '70', 'service_adjustment_base_ampacity_a': '90', 'service_temperature_factor': '0.9', 'service_conductor_count_factor': '0.8', 'service_conductor_ampacity_source_ref': 'Invented same-service-conductor70A base/90A adjustment basis, NOT table data', 'service_adjustment_source_ref': 'Invented.9/.8 factors for arithmetic only, NOT table data', 'same_service_conductor_and_adjustment_scope_confirmed': True, 'service_terminal_basis_11014c_confirmed': True, 'supplied_disconnect_rating_a': '80', 'supplied_bus_rating_a': '80', 'disconnect_rating_source_ref': 'Authored synthetic ordinary single disconnect80A at same voltage, no real product', 'bus_rating_source_ref': 'Authored separately confirmed synthetic bus80A at same voltage', 'equipment_rating_voltage_and_ordinary_use_confirmed': True, 'parallel_service_conductors_present': False, 'grounded_conductor_sizing_requested': False, 'multiple_disconnects_or_special_service_systems_present': False, 'busway_or_other_unmodeled_capacity_basis_present': False, 'rely_on_grounded_conductor_exception': False, 'rely_on_100_percent_assembly_exception': False, 'edition_adoption_confirmed': None},
    ),
    "commercial-feeder-2023": Tool(
        "Bounded commercial office load inventory and feeder comparison; not a service design.",
        CommercialFeederInput, CommercialFeederOutput, commercial_feeder,
        {'scenario_id': 'invented-exclusive-office-feeder', 'voltage_v': '240', 'voltage_and_same_single_phase_ac_scope_source_ref': 'Invented240V same single-phase scope for all loads', 'same_single_phase_ac_voltage_scope_confirmed': True, 'all_served_lighting_receptacles_and_other_loads_accounted_for_confirmed': True, 'lighting_and_receptacles_same_whole_office_scope_confirmed': True, 'served_load_inventory': [{'category': 'hvac', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'motors', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'space_heating', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'water_heating', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'commercial_kitchen', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'evse', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'sign_show_window_track', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}, {'category': 'other_ordinary_equipment', 'status': 'not_served', 'source_ref': 'Authored circuit inventory: category explicitly not served by this studied feeder; not a claim about the whole building', 'other_load_ids': []}], 'other_ordinary_loads': [], 'minimum_lighting': {'reference_edition': '2023', 'occupancy_family': 'office_type', 'demand_basis': 'entire_component_single_factor', 'supplied_demand_category': 'all_other_occupancies', 'scenario_id': 'fictional-office-lighting-minimum', 'occupancy_description': 'Authored office-type minimum-component study; not a real building', 'floor_area_ft2': '1000', 'supplied_unit_load_va_per_ft2': '2.7', 'supplied_demand_percent': '87', 'floor_area_source_ref': 'Invented gross floor area for arithmetic only', 'unit_load_source_ref': 'Invented 2.7 VA/ft2 representing an already-factored source-style rate; NOT an actual 2023 table value', 'demand_source_ref': 'Invented 87 percent for arithmetic plumbing; NOT an actual 2023 all-others demand value', 'ordinary_table_path_selected': True, 'office_classification_confirmed': True, 'floor_area_2205C_basis_confirmed': True, 'source_values_and_footnotes_confirmed': True, 'whole_component_all_other_demand_category_confirmed': True, 'general_lighting_minimum_component_only_confirmed': True, 'mixed_or_other_occupancy_present': False, 'energy_code_alternative_requested': False, 'tiered_or_exceptional_demand_requested': False, 'show_window_track_or_special_load_included': False, 'actual_connected_load_aggregation_requested': False, 'apply_additional_continuous_multiplier': False, 'edition_adoption_confirmed': None}, 'office_receptacles': {'scenario_id': 'invented-receptacle-component', 'edition': '2023', 'connected_load_basis': '220.14(I)', 'connected_load_source_ref': 'Authored inventory of 50 ordinary single/duplex device yokes, not 50 individual sockets. Simulated basis confirmation only.', 'supplied_breakpoint_va': '7300', 'supplied_first_band_percent': '91', 'supplied_remainder_percent': '47', 'breakpoint_source_ref': 'Invented non-table breakpoint for software practice only', 'first_factor_source_ref': 'Invented non-table first factor for software practice only', 'remainder_factor_source_ref': 'Invented non-table remainder factor for software practice only', 'noncontinuous_classification_source_ref': 'Authored simulated independent classification; not inferred from outlet type', 'ordinary_table_220_47_path_selected': True, 'edition_adoption_confirmed': None, 'feeder_service_component_only_confirmed': True, 'connected_basis_independently_established_confirmed': True, 'supplied_2023_values_and_applicability_confirmed': True, 'noncontinuous_load_independently_confirmed': True, 'loads_not_previously_demand_factored_confirmed': True, 'loads_not_already_continuous_factored_confirmed': True, 'dwelling_or_hotel_guest_scope_present': False, 'office_building_scope_present': True, 'continuous_or_mixed_classification_present': False, 'specific_equipment_or_other_special_loads_present': False, 'alternative_table_or_other_demand_treatment_requested': False, 'other_unmodeled_requirements_present': False, 'connected_load_mode': 'ordinary_yoke_count', 'ordinary_single_duplex_yoke_count': 48, 'supplied_va_per_yoke': '137', 'per_yoke_value_source_ref': 'Invented 137 VA/yoke, non-reference practice value only', 'ordinary_single_duplex_inventory_confirmed': True, 'supplied_per_yoke_2023_value_and_applicability_confirmed': True, 'special_or_multi_receptacle_equipment_present': False, 'fixed_multioutlet_assemblies_present': False, 'occupancy_path': 'office_22043', 'office_floor_area_ft2': '1000', 'supplied_office_floor_va_per_ft2': '1.7', 'office_floor_area_source_ref': 'Invented whole office building 5000 ft2 gross area; authored scope, no real job', 'office_floor_unit_source_ref': 'Invented 1.7 VA/ft2 office floor rate, NOT a code source value', 'whole_office_building_inventory_and_area_confirmed': True, 'office_gross_floor_area_2205c_basis_confirmed': True, 'supplied_office_2023_floor_rate_applicability_confirmed': True, 'office_floor_not_previously_factored_confirmed': True, 'mixed_occupancy_or_partial_office_scope_present': False}, 'actual_lighting_current_a': '15', 'actual_lighting_classification': 'continuous', 'actual_driver_luminaire_current_and_classification_source_ref': 'Invented complete luminaire/driver nameplate sum15A at240V, separately authored continuous classification, not breaker capacity', 'all_actual_luminaires_and_drivers_accounted_for_confirmed': True, 'actual_lighting_current_not_continuous_factored_confirmed': True, 'receptacle_component_as_noncontinuous_maximum_load_confirmed': True, 'receptacle_maximum_load_and_classification_source_ref': 'Authored independent Article220/215 maximum-load applicability and noncontinuous classification; no further demand or continuous factor', 'feeder': {'scenario_id': 'fictional-2023-ordinary-feeder', 'conductor_description': 'Fictional single ungrounded feeder candidate; no wire-size or product assertion', 'system': 'ac', 'nominal_voltage_v': '240', 'feeder_conductor_role': 'ungrounded', 'continuous_load_a': '15', 'noncontinuous_load_a': '24.934', 'supplied_31014_ampacity_a': '50', 'supplied_adjusted_ampacity_a': '45', 'load_source_ref': 'Authored fictional per-conductor calculated continuous/noncontinuous current split', 'ampacity_source_ref': 'Invented candidate ampacity bases; not table values or a wire selection', 'article220_calculation_source_ref': 'Authored externally supplied Article 220 calculation basis for practice; no demand table values asserted', 'load_basis_confirmed': True, 'same_conductor_confirmed': True, 'adjustment_scope_confirmed': True, 'edition_adoption_confirmed': None, 'ordinary_path_selected': True, 'rely_on_100_percent_exception': False, 'rely_on_pressure_connector_exception': False, 'rely_on_grounded_conductor_exception': False, 'special_load_rule': False, 'article220_calculated_loads_confirmed': True, 'loads_not_already_continuous_factored_confirmed': True, 'parallel_conductors_present': False, 'service_conductor_minimum_2152C_applies': False}, 'actual_driver_ratings_and_classification_confirmed': True},
    ),
    "receptacle-demand-2023": Tool(
        "2023 bounded non-dwelling receptacle demand using privately sourced bands; no service approval.",
        ReceptacleDemandInput, ReceptacleDemandOutput, receptacle_demand,
        {"scenario_id": "invented-receptacle-study", "edition": "2023", "connected_load_basis": "220.14(I)",
         "connected_load_va": "10000", "connected_load_source_ref": "invented connected load",
         "supplied_breakpoint_va": "7300", "supplied_first_band_percent": "91", "supplied_remainder_percent": "47",
         "breakpoint_source_ref": "invented non-table breakpoint", "first_factor_source_ref": "invented non-table factor",
         "remainder_factor_source_ref": "invented non-table factor", "noncontinuous_classification_source_ref": "invented classification",
         "ordinary_table_220_47_path_selected": True, "edition_adoption_confirmed": None,
         "feeder_service_component_only_confirmed": True, "connected_basis_independently_established_confirmed": True,
         "supplied_2023_values_and_applicability_confirmed": True, "noncontinuous_load_independently_confirmed": True,
         "loads_not_previously_demand_factored_confirmed": True, "loads_not_already_continuous_factored_confirmed": True,
         "dwelling_or_hotel_guest_scope_present": False, "office_building_scope_present": False,
         "continuous_or_mixed_classification_present": False, "specific_equipment_or_other_special_loads_present": False,
         "alternative_table_or_other_demand_treatment_requested": False, "other_unmodeled_requirements_present": False},
    ),
    "lighting-load-2023": Tool(
        "2023 office-type minimum lighting component using privately supplied reference values.",
        LightingLoadInput, LightingLoadOutput, lighting_load,
        {"reference_edition": "2023", "occupancy_family": "office_type", "demand_basis": "entire_component_single_factor",
         "supplied_demand_category": "all_other_occupancies", "scenario_id": "fictional-office",
         "occupancy_description": "Fictional office study", "floor_area_ft2": "1000",
         "supplied_unit_load_va_per_ft2": "2.7", "supplied_demand_percent": "87",
         "floor_area_source_ref": "fictional area", "unit_load_source_ref": "invented rate, not a table value",
         "demand_source_ref": "invented percent, not a table value", "ordinary_table_path_selected": True,
         "office_classification_confirmed": True, "floor_area_2205C_basis_confirmed": True,
         "source_values_and_footnotes_confirmed": True, "whole_component_all_other_demand_category_confirmed": True,
         "general_lighting_minimum_component_only_confirmed": True, "mixed_or_other_occupancy_present": False,
         "energy_code_alternative_requested": False, "tiered_or_exceptional_demand_requested": False,
         "show_window_track_or_special_load_included": False, "actual_connected_load_aggregation_requested": False,
         "apply_additional_continuous_multiplier": False, "edition_adoption_confirmed": None},
    ),
    "conduit-fill-2023": Tool(
        "2023 ordinary conduit count category and area study; privately supplied percentage only.",
        ConduitFillStudyInput, ConduitFillStudyOutput, conduit_fill_study,
        {"mode": "category_and_geometry_only", "reference_edition": "2023", "scenario_id": "fictional-conduit",
         "raceway_description": "fictional round raceway", "conductor_description": "fictional identical conductors",
         "ordinary_insulated_count": 3, "equipment_grounding_count": 1, "bonding_conductor_count": 0,
         "common_insulated_outer_diameter_in": "0.1", "raceway_inner_diameter_in": "1",
         "conductor_dimension_source_ref": "fictional conductor diameter", "raceway_dimension_source_ref": "fictional raceway diameter",
         "inventory_source_ref": "fictional complete inventory", "ordinary_actual_count_path_selected": True,
         "complete_raceway_system_confirmed": True, "all_physical_entries_counted_confirmed": True,
         "identical_round_individual_insulated_conductors_confirmed": True, "dimensions_source_basis_confirmed": True,
         "cable_or_bundled_assembly_present": False, "nipple_case_present": False, "elliptical_or_nonround_present": False,
         "protective_sleeve_only_present": False, "bare_or_other_special_conductor_rule_present": False,
         "other_special_fill_rule_present": False, "rely_on_maximum_count_rounding": False,
         "edition_adoption_confirmed": None, "source_refs": ["Fictional practice; no table values"]},
    ),
    "feeder-ampacity": Tool(
        "2023 ordinary ungrounded feeder comparison using supplied load and ampacity data; no selection.",
        FeederAmpacityInput, FeederAmpacityOutput, feeder_ampacity,
        {"scenario_id": "fictional-feeder", "conductor_description": "fictional candidate", "system": "ac",
         "nominal_voltage_v": "480", "feeder_conductor_role": "ungrounded", "continuous_load_a": "80",
         "noncontinuous_load_a": "40", "supplied_31014_ampacity_a": "145", "supplied_adjusted_ampacity_a": "130",
         "load_source_ref": "fictional load", "ampacity_source_ref": "fictional ratings",
         "article220_calculation_source_ref": "fictional externally supplied load calculation",
         "load_basis_confirmed": True, "same_conductor_confirmed": True, "adjustment_scope_confirmed": True,
         "edition_adoption_confirmed": None, "ordinary_path_selected": True, "rely_on_100_percent_exception": False,
         "rely_on_pressure_connector_exception": False, "rely_on_grounded_conductor_exception": False,
         "special_load_rule": False, "article220_calculated_loads_confirmed": True,
         "loads_not_already_continuous_factored_confirmed": True, "parallel_conductors_present": False,
         "service_conductor_minimum_2152C_applies": False},
    ),
    "branch-ampacity-2023": Tool(
        "2023 ordinary branch ampacity comparisons using separately supplied ratings; no conductor selection.",
        BranchAmpacityInput, BranchAmpacityOutput, branch_ampacity,
        {"scenario_id": "fictional-branch", "conductor_description": "fictional candidate", "continuous_load_a": "20", "noncontinuous_load_a": "10",
         "supplied_31014_ampacity_a": "34", "supplied_adjusted_ampacity_a": "31",
         "load_source_ref": "fictional load", "ampacity_source_ref": "fictional supplied ratings",
         "load_basis_confirmed": True, "loads_not_already_continuous_factored_confirmed": True,
         "same_conductor_confirmed": True, "adjustment_scope_confirmed": True, "edition_adoption_confirmed": None, "ordinary_path_selected": True,
         "rely_on_100_percent_exception": None, "rely_on_pressure_connector_exception": None,
         "special_load_rule": False},
    ),
    "cable-route": Tool(
        "Sequence supported one-cable route sections and compare confirmed pull directions; no pull approval.",
        CableRouteInput, CableRouteOutput, cable_route,
        {"geometry": "horizontal_planar_route", "configuration": "one_cable", "motion": "continuous_dynamic_pull",
         "direction": "forward", "forward_starting_tension_lbf": "25",
         "forward_starting_tension_source_ref": "fictional forward entry tension", "cable_weight_lbf_per_ft": "2",
         "dynamic_friction_coefficient": "0.4", "cable_weight_source_ref": "fictional cable weight",
         "friction_source_ref": "fictional friction", "geometry_source_ref": "fictional horizontal route",
         "scenario_id": "fictional-route", "cable_description": "Fictional cable",
         "sections": [{"kind": "straight", "label": "Straight", "length_ft": "100", "geometry_source_ref": "fictional length"},
                      {"kind": "horizontal_bend", "label": "Bend", "bend_angle_deg": "90", "bend_radius_ft": "3", "geometry_source_ref": "fictional bend"}],
         "source_refs": ["Fictional example"]},
    ),
    "cable-incline": Tool(
        "One-cable straight incline or vertical pull tension; no pull approval.",
        CableInclineInput, CableInclineOutput, cable_incline,
        {"section_kind": "straight_conduit", "configuration": "one_cable", "motion": "continuous_dynamic_pull",
         "pull_direction": "up_slope", "slope_angle_deg": "30", "scenario_id": "fictional-incline",
         "cable_description": "Fictional single cable", "incoming_tension_lbf": "25",
         "cable_weight_lbf_per_ft": "2", "dynamic_friction_coefficient": "0.4", "section_length_ft": "100",
         "tension_source_ref": "fictional incoming tension", "cable_weight_source_ref": "fictional weight",
         "friction_source_ref": "fictional friction", "geometry_source_ref": "fictional geometry",
         "source_refs": ["Fictional example"]},
    ),
    "cable-bend": Tool(
        "Single cable horizontal bend exit tension and sidewall estimate; no pull approval.",
        CableBendInput, CableBendOutput, cable_bend,
        {"geometry": "horizontal_planar_bend", "configuration": "one_cable",
         "motion": "continuous_dynamic_pull", "scenario_id": "fictional-horizontal-bend",
         "cable_description": "Fictional single cable", "incoming_tension_lbf": "105",
         "cable_weight_lbf_per_ft": "2", "dynamic_friction_coefficient": "0.4",
         "bend_angle_deg": "90", "bend_radius_ft": "3", "tension_source_ref": "fictional incoming tension",
         "cable_weight_source_ref": "fictional cable weight", "friction_source_ref": "fictional friction",
         "geometry_source_ref": "fictional bend geometry", "source_refs": ["Fictional example"]},
    ),
    "motor-start": Tool(
        "Preliminary transformer-only motor-start voltage dip from supplied currents and impedance.",
        MotorStartInput, MotorStartOutput, motor_start,
        {"scenario_id": "fictional-motor", "locked_rotor_current_a": "600",
         "transformer_secondary_rated_current_a": "250", "transformer_impedance_percent": "5",
         "locked_rotor_source_ref": "fictional motor data", "transformer_source_ref": "fictional transformer data"},
    ),
    "cable-sidewall": Tool(
        "One cable/common jacket: bend sidewall pressure from supplied outgoing tension and radius; no pull approval.",
        CableSidewallInput, CableSidewallOutput, cable_sidewall,
        {"configuration": "one_cable_or_common_jacket", "tension_basis": "outgoing_bend_tension",
         "scenario_id": "fictional-bend-pressure", "cable_description": "Fictional cable",
         "outgoing_tension_lbf": "600", "bend_radius_ft": "3",
         "tension_source_ref": "fictional bend outgoing tension", "radius_source_ref": "fictional cable-path radius",
         "source_refs": ["Fictional example; no pressure ceiling established"]},
    ),
    "load-schedule": Tool(
        "Sum supplied apparent-power entries and demand factors; no service or feeder design.",
        LoadScheduleInput, LoadScheduleOutput, load_schedule,
        {"scenario_id": "fictional-schedule", "entries": [
            {"label": "load A", "connected_va": "10000", "demand_factor": "1",
             "source_ref": "fictional nameplate", "demand_source_ref": "fictional factor"},
            {"label": "load B", "connected_va": "5000", "demand_factor": "0.8",
             "source_ref": "fictional drawing", "demand_source_ref": "fictional factor"}]},
    ),
    "match-line-count": Tool(
        "Check a quantity across adjacent sheets using one owning view per physical symbol.",
        MatchLineInput, MatchLineOutput, match_line,
        {"item": "Type X", "area": "Training bay", "issue": "Fictional bid", "claimed_each": 3,
         "marks": [
             {"mark_id": key, "role": role, "source": {
                 "document": "Sample.pdf", "sheet": sheet, "revision": "B", "locator": location,
             }}
             for key, role, sheet, location in (
                 ("west-1", "owner", "L1", "Grid B2, north light"),
                 ("west-1", "repeat", "L2", "Left of match line, B2"),
                 ("east-1", "owner", "L2", "Grid C2, north light"),
             )
         ]},
    ),
    "circuit-crosscheck": Tool(
        "Compare cited dedicated equipment tags, panels and all printed positions on a plan and schedule.",
        CircuitCrosscheckInput, CircuitCrosscheckOutput, circuit_crosscheck,
        {"scenario_id": "fictional-heater-circuits",
         "plan": {"scope": "new", "area_id": "Shop", "issue_id": "Bid 2", "entries": [
             {"tag": "UH-1", "panel_id": "HP", "positions": [1, 3],
              "source": {"document": "Practice.pdf", "sheet": "E-201", "revision": "2",
                         "locator": "Grid B2 UH-1 callout"}},
             {"tag": "UH-2", "panel_id": "HP", "positions": [5, 7],
              "source": {"document": "Practice.pdf", "sheet": "E-201", "revision": "2",
                         "locator": "Grid D2 UH-2 callout"}}]},
         "schedule": {"scope": "new", "area_id": "Shop", "issue_id": "Bid 2", "entries": [
             {"tag": "UH-1", "panel_id": "HP", "positions": [5, 7],
              "source": {"document": "Practice.pdf", "sheet": "E-601", "revision": "2",
                         "locator": "HP rows 5,7"}},
             {"tag": "UH-2", "panel_id": "HP", "positions": [1, 3],
              "source": {"document": "Practice.pdf", "sheet": "E-601", "revision": "2",
                         "locator": "HP rows 1,3"}}]}},
    ),
    "panel-directory": Tool(
        "Check each position against an independent panel roster for blank loads, gaps and repeated labels.",
        PanelDirectoryInput, PanelDirectoryOutput, panel_directory,
        {"scenario_id": "fictional-room-labels",
         "roster": {"scope_id": "East type A", "issue_id": "Bid 2", "independent_confirmed": True,
                    "panel_ids": ["A1", "A2"], "positions": [13, 15],
                    "source": {"document": "Practice.pdf", "sheet": "E6", "revision": "2",
                               "locator": "Type A headers and position columns"}},
         "readings": {"scope_id": "East type A", "issue_id": "Bid 2", "panels": [
             {"panel_id": "A1", "source": {"document": "Practice.pdf", "sheet": "E6",
              "revision": "2", "locator": "A1 schedule"},
              "cells": [[13, "loaded", "Bedroom"], [15, "loaded", "Bedroom"]]},
             {"panel_id": "A2", "source": {"document": "Practice.pdf", "sheet": "E6",
              "revision": "2", "locator": "A2 schedule"},
              "cells": [[13, "loaded", "Bedroom"], [15, "loaded", ""]]}]}},
    ),
    "panel-reconciliation": Tool(
        "Compare printed connected and demand VA totals with the cited category rows on each panel.",
        PanelReconciliationInput, PanelReconciliationOutput, panel_reconciliation,
        {"scenario_id": "fictional-panel-review", "panels": [
            {"panel_id": "LP-1", "categories": [
                {"category_id": "Lighting", "connected_va": "2400", "demand_va": "3000",
                 "source_ref": "Practice.pdf, E-601, Rev 2, LP-1 Lighting"},
                {"category_id": "Receptacles", "connected_va": "12000", "demand_va": "11000",
                 "source_ref": "Practice.pdf, E-601, Rev 2, LP-1 Receptacles"}],
             "printed_total": {"connected_va": "14760", "demand_va": "14360",
                               "source_ref": "Practice.pdf, E-601, Rev 2, LP-1 Total"}},
            {"panel_id": "LP-2", "categories": [
                {"category_id": "Lighting", "connected_va": "1600", "demand_va": "2000",
                 "source_ref": "Practice.pdf, E-601, Rev 2, LP-2 Lighting"},
                {"category_id": "Receptacles", "connected_va": "3200", "demand_va": "3200",
                 "source_ref": "Practice.pdf, E-601, Rev 2, LP-2 Receptacles"}],
             "printed_total": {"connected_va": "5160", "demand_va": "5200",
                               "source_ref": "Practice.pdf, E-601, Rev 2, LP-2 Total"}},
        ]},
    ),
    "conductor-options": Tool(
        "Compare supplied ampacity constraints and voltage drop; no code-derived wire selection.",
        ConductorOptionsInput, ConductorOptionsOutput, conductor_options,
        {"scenario_id": "fictional-example", "required_ampacity_a": "250",
         "required_ampacity_source_ref": "fictional supplied demand",
         "options": [{"label": "option A", "allowable_ampacity_a": "300",
                      "ampacity_source_ref": "fictional supplied allowable ampacity",
                      "voltage_drop": {"system": "balanced_three_phase", "source_voltage_v": "440",
                          "current_a": "250", "one_way_length_ft": "750",
                          "resistance_ohm_per_1000ft": "0.063", "reactance_ohm_per_1000ft": "0.037",
                          "power_factor_lagging": "0.8", "limit_percent": "5", "limit_source_ref": "fictional limit",
                          "scenario_id": "fictional-option", "impedance_source_ref": "Southwire guide page 6-13",
                          "source_refs": ["fictional route and load"]}}]},
    ),
    "cable-pull": Tool(
        "One cable in a horizontal straight conduit section; tension arithmetic, no pull approval.",
        CablePullInput, CablePullOutput, cable_pull,
        {"section_kind": "horizontal_straight_conduit", "configuration": "one_cable",
         "motion": "continuous_dynamic_pull", "scenario_id": "fictional-straight-section",
         "cable_description": "fictional single cable", "length_ft": "100",
         "cable_weight_lbf_per_ft": "2", "dynamic_friction_coefficient": "0.4",
         "incoming_tension_lbf": "25", "length_source_ref": "fictional geometry",
         "cable_weight_source_ref": "fictional cable weight", "friction_source_ref": "fictional coefficient",
         "incoming_tension_source_ref": "fictional incoming tension", "source_refs": ["practice only"]},
    ),
    "voltage-drop-given-impedance": Tool(
        "Voltage drop from an impedance you supply (a manufacturer's R and X); the engine's voltage-drop uses its table.",
        VoltageDropInput, VoltageDropOutput, voltage_drop,
        {"system": "balanced_three_phase", "source_voltage_v": "440", "current_a": "250",
         "one_way_length_ft": "750", "resistance_ohm_per_1000ft": "0.063",
         "reactance_ohm_per_1000ft": "0.037", "power_factor_lagging": "0.8",
         "scenario_id": "southwire-practice", "impedance_source_ref": "Southwire guide, page 6-13",
         "source_refs": ["Southwire guide example, page 6-13"]},
    ),
    "electrical-power": Tool(
        "Single-phase or balanced three-phase power and current arithmetic.",
        PowerRequest, PowerOutput, electrical_power,
        {"system": "single_phase", "voltage_basis": "across_single_phase_load", "voltage_v": "240",
         "basis": "current_a", "value": "175", "scenario_id": "fictional-example",
         "source_refs": ["Schneider FA101694 example"]},
    ),
    "transformer-capacity": Tool(
        "Transformer nameplate current, loading and capacity arithmetic; no equipment approval.",
        TransformerInput, TransformerOutput, transformer_capacity,
        {"mode": "check_nameplate", "system": "balanced_three_phase", "voltage_basis": "line_to_line",
         "primary_voltage_v": "480", "secondary_voltage_v": "208", "rated_kva": "75",
         "scenario_id": "fictional-example", "source_refs": ["fictional nameplate"]},
    ),
    "oracle-panel-rows": Tool(
        "Read one panel schedule from Oracle. Save its source transcription or prepare branch loads to confirm.",
        OraclePanelRowsInput, OraclePanelRowsOutput, oracle_panel_rows,
        {"export_directory": "examples/oracle-export", "panel_name": "LP", "sheet_number": "E-601",
         "phase_load_unit": "VA", "phase_load_unit_source": "fictional E-601 Panel LP heading, VA columns",
         "confirmed_no_load_circuits": ["4"]},
    ),
    "unit-convert": Tool(
        "Convert a supplied quantity between supported compatible units, including A and kA.",
        UnitConvertInput, UnitConvertOutput, unit_convert,
        {"value": "27", "source_unit": "ft3", "target_unit": "yd3"},
    ),
    "count-gap": Tool(
        "Check one supplied takeoff and estimate line in each units with optional rates. No app access.",
        CountGapInput, CountGapOutput, count_gap,
        {"takeoff": {"item": "Type A", "area": "Room 104", "issue": "Sample A",
                     "source": "Fictional takeoff row 1", "unit": "each", "count": 24},
         "estimate": {"item": "Type A", "area": "Room 104", "issue": "Sample A",
                      "source": "Fictional estimate row 4", "unit": "each", "count": 18},
         "material_usd_per_each": "85", "hours_per_each": "0.5"},
    ),
    "reading-check": Tool(
        "Compare two supplied readings of the same printed quantity. Check HOLD reasons before using it.",
        ReadingCheckInput, ReadingCheckOutput, reading_check,
        {"checks": [{
            "question": "How deep is the trough?",
            "target": {"object": "trough", "quantity": "depth", "unit": "in"},
            "first": {"object": "trough", "quantity": "depth", "value": "12", "unit": "in",
                      "file": "Practice.pdf", "page": 2, "sheet": "P-2", "revision": "1",
                      "location": "Note 3", "phrase": "Trough depth 12 in"},
            "second": {"object": "trap seal", "quantity": "depth", "value": "3", "unit": "in",
                       "file": "Practice.pdf", "page": 2, "sheet": "P-2", "revision": "1",
                       "location": "Note 3", "phrase": "Trap seal depth 3 in"},
        }]},
    ),
    "concrete-volume": Tool(
        "Rectangular concrete quantity (such as a duct bank) from supplied geometry and allowance.",
        ConcreteVolumeInput, ConcreteVolumeOutput, concrete_volume,
        {"width_ft": "3", "height_ft": "2", "length_ft": "90", "displacement_ft3": "0",
         "extra_ft3": "0", "allowance_fraction": "0.10"},
    ),
    "conduit-fill-picture": Tool(
        "Raceway area picture for any raceway or cable you give dimensions for; the fill rule is not decided.",
        ConduitVisualInput, VisualOutput, conduit_visual,
        {"scenario_id": "fictional-wire", "raceway_label": "supplied raceway",
         "raceway_inner_diameter_in": "0.824", "raceway_source_ref": "fictional supplied dimension",
         "groups": [{"label": "12 AWG stranded building wire", "count": 4,
                     "diameter_in": "0.132", "source_ref": "Southwire SPEC10003, table 1"}]},
    ),
    "rolling-offset": Tool(
        "Ideal rolling-offset geometry with printable views.",
        RollingVisualInput, VisualOutput, rolling_visual,
        {"scenario_id": "fictional-offset", "rise_in": "3", "lateral_in": "4",
         "bend_angle_deg": 30, "dimension_source_ref": "fictional supplied dimensions"},
    ),
}

# The calc engine is Fieldcraft's one engine; every engine calculator runs under its own name.
for _name in engine_names():
    if _name in TOOLS:
        raise RuntimeError(f"Calculator name used twice: {_name}")
    TOOLS[_name] = Tool(engine_summary(_name), EngineRequest, EngineOutput, engine_handler(_name),
                        engine_example(_name), str(engine_skill(_name)))


def _validation_error(error: ValidationError) -> ResultEnvelope:
    issue = error.errors(include_input=False, include_url=False)[0]
    field_path = ".".join(str(part) for part in issue["loc"]) or "request"
    result = error_result(
        issue["type"] if issue["type"] == "unsupported_schema_major" else "invalid_input",
        field_path, issue["msg"], "Correct the field using the tool's input schema and retry.",
    )
    result.questions = [Question(field_path=field_path, prompt="Provide a valid value for this field.",
                                 expected_type=issue["type"],
                                 reason="The calculator does not infer missing or invalid inputs.")]
    return result


def run(name: str, request: Any, *, meter_csv: MeterCsvCapture | None = None) -> ResultEnvelope:
    tool = TOOLS.get(name)
    if tool is None:
        return error_result("unknown_tool", "tool", f"Unknown calculator: {name}",
                            "Run `fieldcraft tools` to list the calculators.", "unsupported")
    try:
        # JSON transport keeps strict scalar types while accepting canonical strings.
        validated = tool.input_model.model_validate_json(json.dumps(request, allow_nan=False))
    except ValidationError as error:
        return _validation_error(error)
    except (ValueError, TypeError) as error:
        return error_result("invalid_input", "request", str(error),
                            "Supply a finite JSON object matching the input schema.")
    try:
        if name == "load-study" and meter_csv is not None:
            output = tool.handler(validated, meter_csv=meter_csv)
        else:
            output = tool.handler(validated)
    except IncompleteInput as error:
        return ResultEnvelope(
            status="incomplete",
            explanation="Additional explicit input is required before calculation.",
            questions=[Question(field_path=error.field_path, prompt=error.prompt,
                                expected_type=error.expected_type, unit=error.unit,
                                reason="The method does not infer missing numerical inputs.")],
        )
    except ValidationError as error:
        return _validation_error(error)
    except ValueError as error:
        result = error_result("invalid_input", "request", str(error),
                              "Correct the supplied values and retry.")
        result.questions = [Question(field_path="request", prompt="Provide a supported finite value.",
                                     expected_type="typed input",
                                     reason="The calculator rejects inferred, malformed, and incompatible input.")]
        return result
    except ArithmeticError:
        # Decimal overflow or lost exactness: report it in the contract, never as a traceback.
        result = error_result("invalid_input", "request",
                              "A supplied value is outside the range this calculator can compute exactly.",
                              "Check the units and size of each supplied value and retry.")
        result.questions = [Question(field_path="request", prompt="Provide values in a realistic range.",
                                     expected_type="typed input",
                                     reason="The calculator does not round away digits it cannot represent.")]
        return result
    except (OSError, RuntimeError, TypeError, AttributeError):
        return error_result("operation_failed", "runtime", "The calculator could not complete.",
                            "Report the toolkit version and calculator name.", "failed")
    try:
        data = tool.output_model.model_validate(output).model_dump(mode="json")
    except ValidationError:
        return error_result("operation_failed", "result", "Calculator output violated its contract.",
                            "Report this toolkit error with its version.", "failed")
    return ResultEnvelope(status="completed", data=data, explanation=tool.summary)
