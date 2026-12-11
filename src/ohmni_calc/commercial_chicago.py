"""Chicago Title 14E references and application checks for the ordinary service study."""

from . import methods, tables
from .calc_commercial_service_study import amount

CODE = "https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/"
AUTHORITY = "Chicago Title 14E"
SERVICES = CODE + "0-0-0-2669704"
CONDUCTORS = CODE + "0-0-0-2669882"
CHECKED_ON = "2026-11-23"
REVIEWED_ADOPTION = {
    "ordinance": "SO2017-5529",
    "effective_from": "2018-03-01",
    "passed_on": "2017-09-06",
}
# Conservative implementation boundary: the consolidated rule review follows
# the 2020 publication of SO2020-4593. This is not an ordinance effective date.
CONSOLIDATED_REVIEW_FROM = "2021-01-01"
LOCAL_RULES = {
    "Chicago service demand": (
        "14E-2-220", CODE + "0-0-0-2669640",
        "Article 220, including 220.61, applies as adopted. The study requires a complete sourced demand schedule.",
    ),
    "Chicago service and disconnect sizing": (
        "14E-2-230", SERVICES,
        "The local changes leave 230.42, 230.79(D) and 230.90(A) in place for the ordinary direct comparison. "
        "The local service route and disconnect provisions also apply.",
    ),
    "Chicago minimum grounded service conductor size": (
        "14E-2-250", CODE + "0-0-0-2669772",
        "250.24(C)(1) and Table 250.102(C)(1) apply as adopted. The amended grounding electrode rules are a separate check.",
    ),
    "Chicago terminal and fault ratings": (
        "14E-1-110", CODE + "0-0-0-2669531",
        "110.9, 110.10 and 110.14(C) apply as adopted.",
    ),
    "Chicago overcurrent devices": (
        "14E-2-240", CODE + "0-0-0-2669760",
        "240.6(A) applies as adopted. Local changes include device access and identification for multiple occupancies "
        "and the ban on tandem breakers.",
    ),
    "Chicago conductor count and adjustment": (
        "14E-3-310", CONDUCTORS,
        "The local table applies an 80% factor for four current-carrying conductors when adjustment is required. "
        "Three need no count adjustment. The subsection on when the neutral counts and the underlying copper "
        "ampacity table remain in place.",
    ),
}
CONSOLIDATED_RULES = {
    "Chicago added-load provisions": (
        "14E-1-110", CODE + "0-0-0-2669531",
        "Local 110.12(D) adds obligations when adding loads. Check the original approval and requirements "
        "for the modified installation.",
    ),
    "Chicago service-entrance route": (
        "14E-3-300", CODE + "0-0-0-2669852",
        "Review the protection at the building entry where the service comes from underground, and check "
        "any environmental air spaces along the route.",
    ),
    "Chicago service equipment scope": (
        "14E-4-408", CODE + "0-0-0-2670169",
        "The local switchboard rules depend on the actual disconnect frame rating and single or sequence arrangement.",
    ),
}
FACT_FIELDS = {
    "source", "raceway", "disconnect_location", "raceway_length_in_building_ft",
    "disconnect_readily_accessible", "disconnect_in_bathroom",
    "ordinary_path_confirmed", "existing_installation_addition",
}
BOOL_FIELDS = (
    "disconnect_readily_accessible", "disconnect_in_bathroom",
    "ordinary_path_confirmed", "existing_installation_addition",
)


def apply(result, basis: dict) -> None:
    """Attach scoped evidence and retain a hold for site application."""
    facts, raceway, length = _read_facts(result.inputs.get("chicago_service"))
    if basis["adopted_edition"] != 2017 or basis["calculation_edition"] != 2017:
        return
    records = basis["adoption_source"]
    # The dispatcher can shorten this adoption's end when a successor is added.
    # Its ordinance, passage and start must still match the reviewed record.
    if (not basis["local_rules_keyed"] or len(records) != 1
            or any(records[0].get(key) != value for key, value in REVIEWED_ADOPTION.items())):
        return
    permit_date = basis.get("permit_date")
    if not permit_date or not CONSOLIDATED_REVIEW_FROM <= permit_date <= CHECKED_ON:
        result.check("Chicago local amendment dates", False,
                     "Confirm the applicable Chicago amendments and electrical permit application date. "
                     f"The consolidated source review covers {CONSOLIDATED_REVIEW_FROM} through {CHECKED_ON}.",
                     state="hold")
        if facts.get("existing_installation_addition") is True:
            result.check("Chicago added-load provisions", False,
                         "Confirm the added-load requirements in effect for this scope and application date.", state="hold")
        return
    for name, (sections, source, scope) in (LOCAL_RULES | CONSOLIDATED_RULES).items():
        result.edition_rule_evidence[name] = {
            "edition": 2017, "authority": AUTHORITY, "sections": sections, "source": source, "scope": scope,
            "status": "reviewed", "checked_on": CHECKED_ON,
            "locator": f"Municipal Code of Chicago, Title 14E, review window {CONSOLIDATED_REVIEW_FROM} through {CHECKED_ON}",
        }
    _check_conductor_adjustment(result)
    _check_service_entrance(result, facts, raceway, length)
    if facts.get("existing_installation_addition") is True:
        result.check("Chicago added-load provisions", False,
                     "Check the original approval and requirements of the modified installation under local 110.12(D).",
                     state="hold")
    result.answer.pop("Chicago, not checked", None)
    result.answer["Chicago"] = ("Title 14E review covers the supported sizing rules and the limited service-entrance "
                                "raceway and disconnect location comparisons. The Chicago service application check "
                                "lists the job evidence still needed.")
    result.check(
        "Chicago service application", False,
        "Review the current one-line and route for the service boundary, any underground segment, splices, "
        "physical protection and disconnect arrangement (14E-2-230). Confirm the device frame and "
        "switchboard arrangement, occupancy access and the breaker type against the applicable local amendments.",
        state="hold",
    )


def _check_conductor_adjustment(result) -> None:
    # The study has already applied the pinned national factor. Verify the equal
    # local factor for the only adjusted count in this study before accepting it.
    if result.answer.get("current_carrying_conductors") != 4:
        return
    name = "chicago_bundling"
    result.use_table(name, edition=2017)
    table = tables.TABLES.get(name, {})
    row = table.get("values", {}).get("4-6")
    if (table.get("columns") != ["from", "to", "factor"]
            or row != [4, 6, 0.8]):
        result.edition_table_evidence[name] = {"edition": 2017, "status": "unverified"}
        result.check("Chicago adjustment factor", False, "The stored Chicago 4–6 conductor row changed.", state="hold")
        return
    national_factor = tables.lookup("bundling_adjustment", "4-6", "factor")
    if national_factor != row[2]:
        result.check("Chicago adjustment factor", False,
                     "The factor used by the study differs from the reviewed Chicago row.", state="hold")
    result.edition_table_evidence[name] = {
        "edition": 2017, "authority": AUTHORITY, "status": "verified", "source": CONDUCTORS,
        "scope": "14E-3-310, the 4–6 conductor row as used for four conductors",
        "checked_on": CHECKED_ON, "verification": f"Compared with the published ordinance on {CHECKED_ON}",
    }
    result.step("Compare Chicago conductor adjustment", "14E-3-310, four current-carrying conductors",
                f"Chicago {row[2]:.0%}, study {national_factor:.0%}")


def _read_facts(facts):
    if facts is None:
        return {}, None, None
    if not isinstance(facts, dict) or any(key not in FACT_FIELDS for key in facts):
        raise ValueError("chicago_service needs named service-entrance facts only.")
    for key in ("source", "raceway", "disconnect_location"):
        if key in facts and (not isinstance(facts[key], str) or not facts[key].strip()):
            raise ValueError(f"Supply chicago_service.{key} as a nonempty string.")
    for key in BOOL_FIELDS:
        if key in facts and type(facts[key]) is not bool:
            raise ValueError(f"Supply chicago_service.{key} as true or false.")
    location = facts.get("disconnect_location")
    if location is not None and location not in ("outdoor", "nearest_point_of_entry", "other"):
        raise ValueError("Supply chicago_service.disconnect_location as outdoor, nearest_point_of_entry, or other.")
    raceway = methods.resolve(facts["raceway"], "chicago_service.raceway").kind if "raceway" in facts else None
    length = amount(facts, "raceway_length_in_building_ft", optional=True)
    return facts, raceway, length


def _check_service_entrance(result, facts, raceway, length) -> None:
    if not facts.get("source"):
        result.check("Chicago service-entrance wiring method", False,
                     "Supply the raceway type and cite the service-entrance segment on the job records "
                     "for the 14E-2-230 comparison.", state="hold")
        return
    name = "Chicago service-entrance wiring method"
    if raceway in ("RMC", "IMC", "EMT"):
        allowed = raceway != "EMT"
        detail = (f"{raceway} is a listed wiring method in 230.43 as amended by 14E-2-230."
                  if allowed else "EMT is outside the service-entrance methods in 230.43 as amended by 14E-2-230.")
        result.check(name, allowed, detail)
    else:
        result.check(name, False, "The ordinary service-entrance method comparison covers RMC, IMC and EMT.",
                     state="hold")
    name = "Chicago service disconnect location"
    location = facts.get("disconnect_location")
    if facts.get("disconnect_in_bathroom") is True or facts.get("disconnect_readily_accessible") is False:
        result.check(name, False, "The supplied location is a bathroom or is not readily accessible "
                     "(230.70(A) as amended by 14E-2-230).")
    elif (facts.get("ordinary_path_confirmed") is not True
            or location not in ("outdoor", "nearest_point_of_entry")
            or facts.get("disconnect_readily_accessible") is not True
            or facts.get("disconnect_in_bathroom") is not False
            or (location == "outdoor" and length not in (None, 0))
            or (location == "nearest_point_of_entry" and (length is None or not 0 < length <= 5))):
        result.check(name, False,
                     "Confirm an ordinary non-dwelling disconnect, with no high-rise multiple-service or remote-control "
                     "arrangement, at a readily accessible non-bathroom location outdoors or nearest the point of entrance. "
                     "Provide the inside raceway length for an indoor disconnect. Runs over 5 ft require separate "
                     "230.6 review.", state="hold")
    else:
        result.check(name, True, "The supplied location fits the ordinary non-dwelling location comparison under "
                     "230.70(A)(2) and (3) as amended by 14E-2-230.")
