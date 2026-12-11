from copy import deepcopy

import pytest

from ohmni_calc import REGISTRY, local_codes, run, tables

NAME = "commercial-service-study"


def chicago_job(**changes):
    job = deepcopy(REGISTRY[NAME]["example"])
    job.update(nec_edition=2017, jurisdiction="chicago", permit_date="2026-11-23", load_basis_edition=2017,
               load_basis="Fictional complete 2017 service demand schedule E-100")
    job.update(changes)
    return job


def local_facts(**changes):
    facts = {
        "source": "Fictional service one-line E-100 revision 2 and entry detail E-101",
        "raceway": "rigid steel conduit",
        "disconnect_location": "nearest_point_of_entry",
        "raceway_length_in_building_ft": "5",
        "disconnect_readily_accessible": True,
        "disconnect_in_bathroom": False,
        "ordinary_path_confirmed": True,
        "existing_installation_addition": False,
    }
    facts.update(changes)
    return facts


def check(result, name):
    return next(check for check in result.checks if check.name == name)


def test_chicago_checks_supported_raceway_and_four_conductors_with_local_hold():
    facts = local_facts()
    result = run(NAME, chicago_job(chicago_service=facts))
    assert result.inputs["chicago_service"] == facts
    assert result.code_basis["adopted_edition"] == result.code_basis["calculation_edition"] == 2017
    assert result.answer["phase_adjusted_ampacity_a"] == "76"
    assert result.edition_table_evidence["chicago_bundling"]["status"] == "verified"
    assert result.edition_table_evidence["chicago_bundling"]["authority"] == "Chicago Title 14E"
    assert result.edition_rule_evidence["Chicago service demand"]["sections"] == "14E-2-220"
    assert result.edition_rule_evidence["Chicago service demand"]["authority"] == "Chicago Title 14E"
    assert result.edition_rule_evidence["Chicago minimum grounded service conductor size"]["sections"] == "14E-2-250"
    assert "RMC is a listed wiring method" in check(result, "Chicago service-entrance wiring method").detail
    assert "fits the ordinary" in check(result, "Chicago service disconnect location").detail
    assert "Chicago, not checked" not in result.answer
    assert "raceway and disconnect location comparisons" in result.answer["Chicago"]
    assert result.code_basis["state"] == "hold"
    assert not any(c.passed for c in result.checks)


def test_chicago_service_emt_and_inaccessible_disconnect_fail_as_drawn():
    result = run(NAME, chicago_job(chicago_service=local_facts(raceway="EMT", disconnect_readily_accessible=False)))
    assert check(result, "Chicago service-entrance wiring method").state == "fail"
    assert check(result, "Chicago service disconnect location").state == "fail"
    assert result.code_basis["state"] == "hold"


def test_chicago_long_inside_route_and_added_load_need_separate_review():
    facts = local_facts(raceway_length_in_building_ft="5.000000000001", existing_installation_addition=True)
    result = run(NAME, chicago_job(chicago_service=facts))
    location = check(result, "Chicago service disconnect location")
    assert location.state == "hold"
    assert "230.6" in location.detail
    addition = check(result, "Chicago added-load provisions")
    assert addition.state == "hold"
    assert "110.12(D)" in addition.detail


def test_chicago_three_conductors_leave_four_conductor_row_unused():
    result = run(NAME, chicago_job(
        current_carrying_conductors=3,
        neutral_exclusion_basis="Fictional load schedule E-100: neutral carries only imbalance with no predominant nonlinear loads",
    ))
    assert result.answer["phase_adjusted_ampacity_a"] == "95"
    assert "chicago_bundling" not in result.edition_table_evidence
    assert result.code_basis["state"] == "hold"


def test_chicago_unreviewed_local_table_change_stays_held(monkeypatch):
    monkeypatch.setitem(tables.TABLES["chicago_bundling"]["values"], "4-6", [4, 6, 0.7])
    result = run(NAME, chicago_job())
    assert result.edition_table_evidence["chicago_bundling"]["status"] == "unverified"
    assert check(result, "Chicago adjustment factor").state == "hold"
    assert result.code_basis["state"] == "hold"


def test_chicago_holds_when_calculated_factor_differs_from_local_row(monkeypatch):
    original_lookup = tables.lookup

    def changed_lookup(name, row, column=None):
        if (name, row, column) == ("bundling_adjustment", "4-6", "factor"):
            return 0.7
        return original_lookup(name, row, column)

    monkeypatch.setattr(tables, "lookup", changed_lookup)
    result = run(NAME, chicago_job())
    assert result.answer["phase_adjusted_ampacity_a"] == "66.5"
    assert "differs from the reviewed Chicago row" in check(result, "Chicago adjustment factor").detail
    assert result.code_basis["state"] == "hold"


@pytest.mark.parametrize("permit_date", [None, "2018-03-01", "2020-12-31"])
def test_chicago_keeps_newer_amendments_out_of_unreviewed_job_dates(permit_date):
    facts = local_facts(raceway="EMT", existing_installation_addition=True)
    result = run(NAME, chicago_job(permit_date=permit_date, chicago_service=facts))
    assert result.code_basis["state"] == "hold"
    assert not any(name.startswith("Chicago") for name in result.edition_rule_evidence)
    assert "chicago_bundling" not in result.edition_table_evidence
    assert not any(item.name == "Chicago service-entrance wiring method" for item in result.checks)
    assert check(result, "Chicago local amendment dates").state == "hold"
    assert "110.12(D)" not in check(result, "Chicago added-load provisions").detail


def test_chicago_withholds_local_installation_findings_after_reference_review():
    result = run(NAME, chicago_job(permit_date="2026-11-24", chicago_service=local_facts(raceway="EMT")))
    assert result.code_basis["adopted_edition"] == 2017
    assert result.code_basis["state"] == "hold"
    assert "chicago_bundling" not in result.edition_table_evidence
    assert not any(name.startswith("Chicago") for name in result.edition_rule_evidence)
    assert not any(c.name == "Chicago service-entrance wiring method" for c in result.checks)
    assert check(result, "Chicago local amendment dates").state == "hold"


def test_chicago_withholds_scope_for_successor_reusing_ordinance_number(monkeypatch):
    adoption = local_codes.CHICAGO_ADOPTION
    original = adoption["codes"][0]
    successor = {**original, "starts": "2026-01-01"}
    monkeypatch.setitem(adoption, "codes", [original, successor])
    facts = local_facts(raceway="EMT")
    prior = run(NAME, chicago_job(permit_date="2025-12-31", chicago_service=facts))
    assert prior.code_basis["adoption_source"][0]["effective_until"] == "2025-12-31"
    assert check(prior, "Chicago service-entrance wiring method").state == "fail"
    later = run(NAME, chicago_job(permit_date="2026-01-01", chicago_service=facts))
    assert later.code_basis["adopted_edition"] == 2017
    assert later.code_basis["state"] == "hold"
    assert "chicago_bundling" not in later.edition_table_evidence
    assert not any(name.startswith("Chicago") for name in later.edition_rule_evidence)
    assert not any(c.name == "Chicago service-entrance wiring method" for c in later.checks)


@pytest.mark.parametrize("facts", [[], {"typo": True}, {"source": " "}, {"disconnect_readily_accessible": "true"}])
def test_chicago_service_requires_typed_facts(facts):
    with pytest.raises(ValueError, match="chicago_service"):
        run(NAME, chicago_job(chicago_service=facts))
