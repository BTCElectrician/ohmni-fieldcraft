"""Naperville rules for the bounded commercial service study."""

from decimal import Decimal
from fractions import Fraction

from .calc_commercial_service_study import amount, copper_size_order
from .commercial_edition_sources import COPPER_SIZES, TABLE_SCOPE
from .core import Result

ELECTRICAL_CODE = (
    "https://library.municode.com/il/naperville/codes/code_of_ordinances"
    "?nodeId=TIT5BURE_CH1BUCO_ARTFELCO"
)
UTILITY_HANDBOOK = (
    "https://www.naperville.il.us/DocumentCenter/View/793/"
    "Electric-Service-Rules-and-Policies---Updated-April-2021-PDF-"
)
UTILITY_STANDARDS = (
    "https://www.naperville.il.us/DocumentCenter/View/792/"
    "DPU-E-Service-Requirements-and-Reference-Standards-PDF?bidId="
)
REVIEWED_THROUGH = "2026-11-23"
# The published handbook is labeled April 2021. Its exact effective day and
# the wording of previous versions are outside the dated review.
HANDBOOK_REVIEW_FROM = "2021-05-01"
UTILITY_STANDARDS_FROM = "2026-02-01"
ADOPTIONS = {
    (2017, "18-141", "2019-03-01"): ("Municode Supplement 64 (March 8, 2019)", "2026-03-31"),
    (2023, "26-010", "2026-04-01"): ("Municode Supplements 99 and 102", REVIEWED_THROUGH),
}
LAYOUT_FACTS = {
    "load_breaking_disconnect": "a main mechanical load-breaking disconnect",
    "disconnect_outside": "the main disconnect outdoors",
    "disconnect_adjacent_to_meter": "the main disconnect adjacent to the meter socket",
    "disconnect_on_meter_load_side": "the main disconnect on the meter's load side",
}
BOOLEAN_FACTS = (
    "permanent_service", "individual_metered", "handbook_applicability_confirmed",
    "utility_project_records_confirmed", "standard_meter_socket_confirmed", *LAYOUT_FACTS,
)
WIRING_METHODS = ("individual-conductors-in-raceway", "type-se", "other")
SUPPLY_METHODS = ("overhead", "underground")
REQUIRED_RECORDS = {
    "load_balance_source": "DPU-E load-balance basis for the submitted phase assignments (handbook §5)",
    "conductor_approval_source": "DPU-E conductor approval with the service point, sizes, counts and identified "
                                 "grounded conductor (handbook §§10.10, 22.3.B)",
    "equipment_approval_source": "DPU-E approval of the studied service equipment, metering arrangement and disconnect "
                                 "placement (handbook §11.3, E50-0020 notes 3 and 18)",
    "fault_supply_source": "DPU-E fault-current supply data used in the study's fault calculation at the equipment (E20-3020)",
}
TEXT_FACTS = ("source", "utility", "standards_revision", "underground_disconnect_approval_source", *REQUIRED_RECORDS)
RATING_FACTS = ("service_rating_a", "disconnect_rating_a", "meter_socket_rating_a")


def read_service(raw: object) -> dict:
    """Validate optional facts without treating absent observations as false."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError("Supply naperville_service as an object containing the sourced service facts.")
    allowed = {"service_wiring_method", "service_supply_method", "utility_demand_kw",
               *BOOLEAN_FACTS, *TEXT_FACTS, *RATING_FACTS}
    unknown = sorted(str(key) for key in set(raw) - allowed)
    if unknown:
        raise ValueError("Unknown naperville_service facts: " + ", ".join(unknown) + ".")
    for key in BOOLEAN_FACTS:
        if key in raw and type(raw[key]) is not bool:
            raise ValueError(f"Give naperville_service.{key} as true or false, or omit it when unknown.")
    for key in TEXT_FACTS:
        if key in raw and (not isinstance(raw[key], str) or not raw[key].strip()):
            raise ValueError(f"Give naperville_service.{key} as nonblank text, or omit it when unknown.")
    for key in RATING_FACTS:
        if key in raw and (type(raw[key]) is not int or raw[key] <= 0):
            raise ValueError(f"Give naperville_service.{key} as a positive whole number of amperes.")
    if "service_wiring_method" in raw and raw["service_wiring_method"] not in WIRING_METHODS:
        raise ValueError("Give naperville_service.service_wiring_method as " + ", ".join(WIRING_METHODS) + ".")
    if "service_supply_method" in raw and raw["service_supply_method"] not in SUPPLY_METHODS:
        raise ValueError("Give naperville_service.service_supply_method as overhead or underground.")
    if "utility_demand_kw" in raw:
        amount(raw, "utility_demand_kw")
    return raw


def apply(result: Result, basis: dict) -> None:
    """Use dated municipal evidence and compare documented utility facts."""
    facts = read_service(result.inputs.get("naperville_service"))
    result.use_table("local_naperville")
    edition = basis["adopted_edition"]
    when = basis["permit_date"]
    records = basis["adoption_source"]
    record = records[0] if edition is not None and when and len(records) == 1 else {}
    key = (edition, record.get("ordinance"), record.get("effective_from"))
    if key not in ADOPTIONS or record.get("edition") != edition:
        basis["reasons"].append("Naperville local review requires a plan-submission date matched to Ordinance 18-141 or 26-010.")
        return
    locator, reviewed_until = ADOPTIONS[key]
    until = min(reviewed_until, record.get("effective_until") or reviewed_until)
    _, ordinance, starts = key
    if not starts <= when <= until:
        basis["reasons"].append(f"Naperville local sources for Ordinance {ordinance} were reviewed for "
                                f"plans submitted {starts} through {until}. Confirm the requirements for {when}.")
        return
    tables = ", ".join(reference.split(",")[0] for reference in TABLE_SCOPE.get(edition, {}).values() if reference)
    result.answer["code used"] = f"Naperville: NEC {edition} under Ordinance {ordinance}, plans submitted {when}."
    result.answer.pop("Naperville, not checked", None)
    result.answer.pop("Naperville, how sure", None)
    result.answer["Naperville, study scope"] = (
        f"Municipal electrical amendments compared with the published ordinance on {REVIEWED_THROUGH}, and the documented "
        "utility comparisons shown in this study."
    )
    result.edition_rule_evidence["Naperville electrical amendments"] = {
        "edition": edition,
        "authority": "Naperville Municipal Code",
        "status": "reviewed",
        "sections": "Naperville Municipal Code §§5-1F-1 through 5-1F-5",
        "locator": f"{locator}, Ordinance {ordinance}, plans submitted from {starts} through {until}",
        "source": ELECTRICAL_CODE,
        "scope": (
            f"Article F makes no changes to the four NEC tables used here ({tables}). "
            "Section 5-1F-4 restricts Types NM, NMC and NMS and limits Type SE to temporary wiring."
        ),
        "checked_on": REVIEWED_THROUGH,
    }
    wiring_matches = _compare_wiring(result, facts)

    utility = facts.get("utility", "").strip().lower()
    if not utility or not facts.get("source"):
        basis["reasons"].append(
            "Naperville utility scope: identify the serving utility and cite its dated project service record."
        )
        return
    if utility != "dpu-e":
        basis["reasons"].append(
            "Naperville utility scope: this comparison covers DPU-E. Supply the serving utility's separate requirements."
        )
        return
    if when < HANDBOOK_REVIEW_FROM:
        basis["reasons"].append(
            "Confirm the contemporaneous DPU-E handbook. The published April 2021 copy is outside "
            "this plan date's reviewed utility basis."
        )
        return
    if facts.get("handbook_applicability_confirmed") is not True:
        basis["reasons"].append(
            "Confirm the published DPU-E handbook applies to this service and identify any written alternate arrangement."
        )
        return
    result.edition_rule_evidence["Naperville City utility commercial service"] = {
        "edition": edition,
        "authority": "Naperville DPU-E",
        "status": "reviewed",
        "sections": "Code §8-1B-1, DPU-E handbook §§5, 8.3, 10, 11 and 22",
        "locator": "DPU-E Electric Service Rules and Policies, April 2021 copy, Part 1, PDF pp. 18–23, 29–31",
        "source": UTILITY_HANDBOOK,
        "scope": (
            "The serving utility requires load balancing, approval of service conductor sizes and numbers "
            "at its connection, service entrance equipment approval, and a main disconnect for individual metered "
            "commercial service. Section 5 gives no numerical load-balance tolerance. Use the project-specific "
            "DPU-E basis for the submitted phase assignments. Section 8.3 limits the ordinary three-phase service "
            "class by utility demand and requires utility approval for exceptions. Section 22.3.B calls for an "
            "identified full-sized grounded conductor."
        ),
        "checked_on": REVIEWED_THROUGH,
    }
    layout_matches = _compare_disconnect(result, facts)
    in_scope = _check_utility_scope(result, basis, facts)
    if wiring_matches and layout_matches and in_scope:
        result.edition_table_evidence["local_naperville"] = {
            "edition": edition,
            "authority": "Naperville Municipal Code and DPU-E",
            "status": "verified",
            "source": UTILITY_STANDARDS,
            "scope": (
                "Ord. 26-010 and DPU-E 2026.1, one permanent, individual metered 208Y/120 V commercial "
                "service up to 200 A. The selected NEC tables remain applicable. Local comparison covers "
                "the service wiring, full-size neutral, meter socket, main disconnect and project records "
                "confirmed for this candidate by the user."
            ),
            "verification": f"Compared with the published ordinance and utility standards on {REVIEWED_THROUGH}",
        }


def _compare_wiring(result: Result, facts: dict) -> bool:
    name = "Naperville permanent service wiring restriction"
    method = facts.get("service_wiring_method")
    if not facts.get("source") or facts.get("permanent_service") is not True or method not in WIRING_METHODS[:2]:
        result.check(name, False, "Confirm the permanent service wiring method from the one-line or specifications.",
                     state="hold")
    elif method == "type-se":
        result.check(name, False, "Section 5-1F-4 allows Type SE cable for temporary wiring only.")
    else:
        result.check(name, True, "The reported individual conductors in raceway fall outside the §5-1F-4 "
                     "cable restrictions. Raceway suitability and utility connection require project review.")
        return True
    return False


def _compare_disconnect(result: Result, facts: dict) -> bool:
    name = "Naperville utility main disconnect arrangement"
    rating = facts.get("service_rating_a")
    if (facts.get("permanent_service") is not True or facts.get("individual_metered") is not True
            or rating is None or rating > 1200):
        result.check(name, False, "Confirm DPU-E handbook §§11.5–11.6 apply to the permanent, individually "
                     "metered service at 1200 A or less, including the absence of an approved alternate arrangement.",
                     state="hold")
        return False
    missing = [label for key, label in LAYOUT_FACTS.items() if key not in facts]
    contrary = [label for key, label in LAYOUT_FACTS.items() if facts.get(key) is False]
    if contrary:
        result.check(name, False, "DPU-E handbook §§11.5–11.6 require " + ", ".join(contrary) + ".")
    elif missing:
        result.check(name, False, "Verify " + ", ".join(missing) + " against the dated one-line and utility record.",
                     state="hold")
    else:
        result.check(name, True, "The sourced arrangement supplies the load-breaking device, outdoor location, "
                     "meter adjacency and load-side placement required by DPU-E handbook §§11.5–11.6.")
        return True
    return False


def _check_utility_scope(result: Result, basis: dict, facts: dict) -> bool:
    reasons = basis["reasons"]
    prior_reason_count = len(reasons)
    current_standard = basis["permit_date"] >= UTILITY_STANDARDS_FROM and facts.get("standards_revision") == "2026.1"
    if basis["adopted_edition"] != 2023:
        reasons.append("Historical NEC 2017 service applications require separate review. "
                       "DPU-E 2026.1 took effect on February 1, 2026, on its own schedule.")
    if not current_standard:
        reasons.append("Naperville utility scope requires the applicable project revision of the DPU-E standards. "
                       "The reviewed DPU-E 2026.1 basis is effective from February 1, 2026.")
    else:
        result.edition_rule_evidence["Naperville City utility service equipment"] = {
            "edition": basis["adopted_edition"],
            "authority": "Naperville DPU-E",
            "status": "reviewed",
            "sections": "DPU-E 2026.1 §§6 and 8.2, C50-3310, E50-0020 and E20-3020",
            "locator": "DPU-E Electric Service Requirements and Reference Standards, PDF pp. 7–9, 28, 40–43",
            "source": UTILITY_STANDARDS,
            "scope": (
                "The main load-breaking device must be rated for the service size. Metering and disconnect "
                "arrangements differ by service voltage and size. Section 6 requires the City-adopted NEC. "
                "E50-0020 note 1 names the 2017 NEC current when it was revised. E20-3020 is transformer-secondary fault data. "
                "Use actual service and study-terminal fault evidence."
            ),
            "checked_on": REVIEWED_THROUGH,
        }
    rating = facts.get("service_rating_a", 0)
    service_class_matches = (
        Decimal(str(result.inputs.get("line_to_line_voltage_v", 0))) == 208
        and Decimal(str(result.inputs.get("line_to_neutral_voltage_v", 0))) == 120
        and 0 < rating <= 200
    )
    if not service_class_matches:
        reasons.append("This utility comparison covers 208Y/120 V services through 200 A. "
                       "Check the applicable service class and metering and disconnect requirements.")
    device = amount(result.inputs, "service_device_a", optional=True)
    demand = amount(facts, "utility_demand_kw", optional=True)
    if demand is None:
        reasons.append("Supply the project demand in kW from the dated DPU-E service record (handbook §8.3).")
    elif not 60 <= demand <= 750:
        reasons.append(f"DPU-E's reported {demand} kW demand falls outside its ordinary three-phase 120/208 V "
                       "service range of 60–750 kW (§8.3). Verify the utility's service class or written exception.")
    elif service_class_matches and (Fraction(demand) * 1000) ** 2 > 3 * (208 * rating) ** 2:
        reasons.append(f"The reported {demand} kW utility demand exceeds the nominal capacity of this "
                       f"{rating} A, 208Y/120 V service. Resolve the utility demand and rating for the same service.")
    elif (service_class_matches and device and device < rating
          and (Fraction(demand) * 1000) ** 2 > 3 * (208 * Fraction(device)) ** 2):
        reasons.append(f"The reported {demand} kW utility demand exceeds nominal capacity at the studied "
                       f"{device} A protection rating. Reconcile the demand and protection for this service.")
    if rating and device is not None and device > rating:
        reasons.append("The studied protection device exceeds the reported utility service rating. "
                       "Confirm both ratings against the same approved service arrangement.")
    if facts.get("utility_project_records_confirmed") is not True:
        reasons.append("Confirm that the DPU-E records cover these phase assignments, conductor sizes and counts, "
                       "equipment and metering, and the supply faults used in this candidate's terminal fault study.")
    for key, label in REQUIRED_RECORDS.items():
        if key not in facts:
            reasons.append("Naperville utility evidence needed: " + label + ".")
        else:
            result.step("Project record supplied for " + label, substitution=facts[key])
    if (not current_standard or not service_class_matches or facts.get("permanent_service") is not True
            or facts.get("individual_metered") is not True):
        return False
    disconnect_matches = _compare_disconnect_rating(result, facts)
    neutral_matches = _compare_neutral(result, facts)
    socket_matches = _compare_meter_socket(result, facts)
    routing_matches = _check_underground_disconnect(result, facts)
    return (disconnect_matches and neutral_matches and socket_matches and routing_matches
            and len(reasons) == prior_reason_count)


def _compare_disconnect_rating(result: Result, facts: dict) -> bool:
    name = "Naperville utility main disconnect rating"
    service_rating = facts["service_rating_a"]
    disconnect_rating = facts.get("disconnect_rating_a")
    if disconnect_rating is None:
        result.check(name, False, "Verify the DPU-E service rating and the main disconnect nameplate rating.",
                     state="hold")
        matches = False
    else:
        matches = disconnect_rating >= service_rating
        result.check(name, matches,
                     f"{disconnect_rating} A main disconnect and {service_rating} A service (DPU-E 2026.1 §8).")
    equipment_name = "Naperville utility service equipment rating"
    equipment_input = result.inputs.get("service_equipment_limit_a")
    if equipment_input is None or Decimal(str(equipment_input)) <= 0:
        result.check(equipment_name, False, "Verify the exact service equipment rating for the agreed utility service.",
                     state="hold")
        return False
    equipment_rating = Decimal(str(equipment_input))
    equipment_matches = equipment_rating >= service_rating
    result.check(equipment_name, equipment_matches,
                 f"{equipment_rating} A reported service equipment limit and {service_rating} A utility service.")
    return matches and equipment_matches


def _compare_neutral(result: Result, facts: dict) -> bool:
    name = "Naperville utility grounded service conductor size"
    phase = result.inputs.get("phase_conductor_size")
    neutral = result.inputs.get("neutral_conductor_size")
    if phase not in COPPER_SIZES or neutral not in COPPER_SIZES:
        result.check(name, False, "Confirm the sizes of the single copper phase and grounded service conductors.", state="hold")
        return False
    full_size = copper_size_order(neutral) >= copper_size_order(phase)
    explicit_detail = facts.get("service_supply_method") == "underground" and 100 <= facts["service_rating_a"] <= 200
    if not full_size and not explicit_detail:
        result.check(name, False, "Confirm DPU-E’s interpretation of full-size for this service and resolve the "
                     "smaller grounded conductor before using the result (handbook §22.3.B).", state="hold")
        return False
    source = "handbook §22.3.B and DPU-E 2026.1 C50-3310 note 8" if explicit_detail else "handbook §22.3.B"
    result.check(name, full_size, f"Copper neutral {neutral} AWG compared with copper phase {phase} AWG ({source}). "
                 "Confirm the grounded conductor identification on the job records.")
    return full_size


def _compare_meter_socket(result: Result, facts: dict) -> bool:
    name = "Naperville utility commercial meter socket"
    rating = facts.get("meter_socket_rating_a")
    service_rating = facts["service_rating_a"]
    standard = facts.get("standard_meter_socket_confirmed")
    if rating is not None and rating < 200:
        result.check(name, False, f"The reported {rating} A meter socket is below the 200 A socket requirement "
                     "for this service class (DPU-E E50-0020 note 11).")
    elif standard is False:
        result.check(name, False, "The reported meter socket does not match the ordinary commercial 208Y/120 V "
                     "arrangement in E50-0020.")
    elif standard is None or rating is None:
        result.check(name, False, "Confirm the 200 A socket class, ringless lever bypass with full-load capability, "
                     "and seven jaws for Form 16S with no instrument transformers (DPU-E E50-0020).", state="hold")
    else:
        result.check(name, True, f"The sourced E50-0020 socket arrangement is rated {rating} A for the "
                     f"{service_rating} A utility service. DPU-E approval of its location, access and clearances still applies.")
        return True
    return False


def _check_underground_disconnect(result: Result, facts: dict) -> bool:
    name = "Naperville utility supply route and disconnect detail"
    supply = facts.get("service_supply_method")
    if supply == "overhead":
        return True
    approval = facts.get("underground_disconnect_approval_source")
    if supply is None or not approval:
        result.check(name, False, "Confirm the project supply route. For underground service, cite DPU-E’s "
                     "resolution of the project disconnect arrangement under C50-3310 note 2.2, §8.2 and "
                     "E50-0020 note 18.", state="hold")
        return False
    result.step("Project record confirming the underground disconnect arrangement", substitution=approval)
    return True
