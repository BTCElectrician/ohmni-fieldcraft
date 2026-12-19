"""Exercise the public engine with its real edition gate enabled."""

import json

import pytest

from ohmni_calc import REGISTRY, run
from ohmni_calc import edition_policy, local_codes
from ohmni_calc.core import Result, to_json


def _wire_study(**changes):
    job = {
        "material": "cu", "size": "12", "insulation": "90C", "ambient_c": 40, "ccc": 6,
        "continuous_amps": 16, "noncontinuous_amps": 0, "rooftop_in_sun": "no", "nipple": "no",
        "wet_location": "no",
    }
    return run("wire-derating", job | changes)


@pytest.mark.parametrize(("submission_date", "adopted_edition"), [
    (None, None), ("2018-12-31", None), ("2019-01-01", None), ("2019-02-28", None),
    ("2019-03-01", 2017), ("2026-03-31", 2017),
    ("2026-04-01", 2023), ("2026-11-23", 2023),
])
def test_naperville_accepts_submission_date_and_runs_its_edition(submission_date, adopted_edition):
    # Naperville runs the 2017 tables while it enforced 2017 (before 2026-04-01) and the 2023 tables from then on;
    # an unsettled date runs the 2023 default. Every case holds: the town's own amendments are not reviewed.
    result = _wire_study(jurisdiction="City of Naperville", permit_date=submission_date)
    assert result.code_basis["adopted_edition"] == adopted_edition
    expected = 2017 if adopted_edition == 2017 else 2023
    assert result.code_basis["calculation_edition"] == expected
    assert result.code_basis["table_edition"] == expected
    assert result.table_edition == expected
    assert result.code_basis["state"] == "hold"
    assert result.answer["usable ampacity"] == "20.0 A"
    assert result.answer["the load"].startswith("Provisional comparison")
    assert not any(check.passed for check in result.checks)
    assert "[PASS]" not in result.worksheet()
    assert "Code check on hold" in result.figure_svg
    assert "carries the" not in result.figure_svg
    assert "PASS" not in result.figure_svg
    if adopted_edition == 2023:
        assert result.edition_table_evidence["ampacity_cu"]["status"] == "machine_checked"
        assert result.edition_table_evidence["ampacity_cu"]["edition"] == 2023
        assert result.code_basis["adoption_source"][0]["effective_from"] == "2026-04-01"
        assert result.code_basis["adoption_source"][0]["passed_on"] == "2026-02-17"
        assert "Checked against the printed 2023 NEC on 2026-12-10: " in result.worksheet()
        assert "Code edition: NEC 2023: Naperville enforces it" in result.worksheet()
    elif adopted_edition == 2017:
        source = result.code_basis["adoption_source"][0]
        assert source["effective_from"] == "2019-03-01"
        assert source["effective_until"] == "2026-03-31"
        assert source["ordinance"] == "18-141"
        assert source["passage_url"].startswith("https://")
        assert "20190421182922" in source["timing_url"]
        assert result.edition_table_evidence["local_naperville"]["status"] == "unverified"
        assert result.edition_table_evidence["ampacity_cu"]["edition"] == 2017
        assert "Local amendments for this adoption still need verification" in result.answer["code used"]
        assert "Code edition: NEC 2017: Naperville enforces it" in result.worksheet()
    elif submission_date:
        assert "local_naperville" not in result.tables_used
        assert any("Confirm the adopted edition" in reason for reason in result.code_basis["reasons"])
    else:
        assert [item["edition"] for item in result.code_basis["adoption_source"]] == [2017, 2023]
        assert any("plan-submission date" in reason for reason in result.code_basis["reasons"])


@pytest.mark.parametrize(("permit_date", "adopted_edition"), [
    (None, 2017), ("2018-02-28", None), ("2018-03-01", 2017),
])
def test_chicago_adoption_records_distinguish_passage_and_effective_dates(permit_date, adopted_edition):
    basis = edition_policy.resolve("chicago", None, None, permit_date=permit_date)
    assert basis["adopted_edition"] == adopted_edition
    assert basis["permit_date"] == permit_date
    assert basis["local_rules_keyed"] is (adopted_edition is not None)
    if adopted_edition:
        source = basis["adoption_source"][0]
        assert source["effective_from"] == "2018-03-01"
        assert source["passed_on"] == "2017-09-06"
        assert source["timing_url"].startswith("https://")
    else:
        assert "permit application" in basis["reasons"][0]


def test_future_adoption_preserves_both_prior_naperville_editions(monkeypatch):
    rec = local_codes.TOWNS["naperville"]
    future = {"edition": 2026, "starts": "2028-01-01", "until": "2028-12-31",
              "adopted": "Synthetic future ordinance", "url": "https://example.com/future-adoption"}
    monkeypatch.setitem(rec, "codes", [future, *rec["codes"]])

    before = _wire_study(jurisdiction="naperville", permit_date="2027-12-31")
    after = _wire_study(jurisdiction="naperville", permit_date="2028-01-01")
    expired = _wire_study(jurisdiction="naperville", permit_date="2029-01-01")
    earlier = _wire_study(jurisdiction="naperville", permit_date="2026-03-31")

    assert before.code_basis["adopted_edition"] == 2023
    assert before.code_basis["adoption_source"][0]["effective_until"] == "2027-12-31"
    assert after.code_basis["adopted_edition"] == 2026
    assert after.code_basis["state"] == "hold"
    assert not after.code_basis["local_rules_keyed"]
    assert expired.code_basis["adopted_edition"] is None
    assert earlier.code_basis["adopted_edition"] == 2017


def test_new_chicago_ordinance_cannot_inherit_old_local_rules(monkeypatch):
    rec = local_codes.CHICAGO_ADOPTION
    successor = {"edition": 2017, "starts": "2028-01-01",
                 "adopted": "Synthetic replacement ordinance", "url": "https://example.com/replacement"}
    monkeypatch.setitem(rec, "codes", [*rec["codes"], successor])

    result = _wire_study(jurisdiction="chicago", permit_date="2028-01-01")

    assert result.code_basis["adopted_edition"] == result.code_basis["calculation_edition"] == 2017
    assert result.code_basis["state"] == "hold"
    assert "chicago_bundling" not in result.tables_used
    assert any("Verified local Chicago rules are missing" in reason for reason in result.code_basis["reasons"])


def test_undated_chicago_commercial_study_discloses_current_edition_presumption():
    name = "commercial-service-study"
    result = run(name, REGISTRY[name]["example"] | {"jurisdiction": "City of Chicago, Illinois"})

    assert result.code_basis["adopted_edition"] == 2017
    assert result.code_basis["permit_date"] is None
    assert result.code_basis["state"] == "hold"
    assert any("Confirm the permit application date for historical work" in warning for warning in result.warnings)


@pytest.mark.parametrize(("permit_date", "adopted"), [
    ("2021-12-31", None), ("2022-01-01", 2020), ("2026-12-31", 2020), ("2027-01-01", 2023), (None, None),
])
def test_unincorporated_dupage_applies_only_reviewed_adoption_history(permit_date, adopted):
    result = _wire_study(jurisdiction="Unincorporated Du Page County, IL", permit_date=permit_date)
    assert result.code_basis["adopted_edition"] == adopted
    assert result.code_basis["state"] == "hold"
    if adopted == 2020:
        assert result.code_basis["adoption_source"][0]["effective_from"] == "2022-01-01"
    if adopted == 2023:
        source = result.code_basis["adoption_source"][0]
        assert source["ordinance"] == "DC-O-0039-26"
        assert source["passed_on"] == "2026-10-13"
        assert source["effective_from"] == "2027-01-01"
    if permit_date is None:
        assert "January 1, 2022 through December 31, 2026" in result.answer["code used"]


def test_explicit_overlap_holds_without_preferring_later_adoption(monkeypatch):
    rec = local_codes.TOWNS["naperville"]
    successor = {"edition": 2026, "starts": "2026-03-01", "until": "2026-03-10",
                 "adopted": "Synthetic overlapping ordinance", "url": "https://example.com/overlap"}
    monkeypatch.setitem(rec, "codes", [*rec["codes"], successor])

    result = _wire_study(jurisdiction="Naperville", permit_date="2026-03-05")

    assert result.code_basis["adopted_edition"] is None
    assert {record["edition"] for record in result.code_basis["adoption_source"]} == {2017, 2026}
    assert result.code_basis["state"] == "hold"


def test_chicago_uses_2017_and_keeps_amendment_comparison_visible():
    result = _wire_study(jurisdiction="chicago", nec_edition=2017)
    assert result.code_basis["adopted_edition"] == result.code_basis["calculation_edition"] == 2017
    assert result.code_basis["state"] == "hold"
    assert result.edition_table_evidence["ampacity_cu"]["status"] == "machine_checked"
    assert result.edition_table_evidence["chicago_bundling"]["status"] == "unverified"
    chicago_check = next(check for check in result.checks if "nine current-carrying" in check.name)
    assert chicago_check.state == "hold"
    assert "9 or fewer" in chicago_check.detail
    serialized = json.loads(to_json(result))
    assert serialized["code_basis"]["adopted_edition"] == 2017
    assert not any(check["passed"] for check in serialized["checks"])


def test_conflicting_editions_and_bad_dates_do_not_choose_the_newest():
    result = _wire_study(jurisdiction="chicago", nec_edition="NEC 2023")
    assert result.code_basis["requested_edition"] == 2023
    assert result.code_basis["adopted_edition"] == 2017
    assert result.code_basis["state"] == "hold"
    assert any("was requested" in reason for reason in result.code_basis["reasons"])
    with pytest.raises(ValueError, match="plans were submitted"):
        _wire_study(jurisdiction="naperville", permit_date="20260401")
    with pytest.raises(ValueError, match="nec_edition"):
        _wire_study(nec_edition="chicago")


def test_no_code_math_keeps_its_comparisons_even_with_an_explicit_jurisdiction():
    example = REGISTRY["power"]["example"]
    plain = run("power", example)
    result = run("power", example | {"jurisdiction": "naperville", "nec_edition": 2023})
    assert result.code_basis["state"] == "edition_independent"
    assert result.code_basis["calculation_edition"] is None
    assert result.checks == plain.checks
    assert result.figure_svg == plain.figure_svg


def test_unkeyed_historical_rules_hold_code_checks_without_wiring_facts():
    for name, answer in (("pull-box", "box"), ("power-factor-harmonics", "capacitor wire")):
        result = run(name, REGISTRY[name]["example"] | {"jurisdiction": "Naperville", "permit_date": "2026-03-31"})
        assert result.code_basis["state"] == "hold"
        assert "local_naperville" in result.edition_table_evidence
        assert result.answer[answer].startswith("Provisional")
        assert not any(c.passed for c in result.checks)


def test_successor_in_an_undated_town_cannot_backdate_or_inherit_its_rules(monkeypatch):
    rec = local_codes.TOWNS["lisle"]
    successor = {"edition": 2017, "starts": "2028-01-01", "adopted": "Synthetic ordinance"}
    monkeypatch.setitem(rec, "codes", [*rec["codes"], successor])
    early = _wire_study(jurisdiction="Lisle", permit_date="1900-01-01")
    assert early.code_basis["adopted_edition"] is None and early.code_basis["state"] == "hold"
    later = _wire_study(jurisdiction="Lisle", permit_date="2028-01-01")
    assert later.code_basis["adopted_edition"] == 2017 and not later.code_basis["local_rules_keyed"]
    assert later.code_basis["state"] == "hold"


@pytest.mark.parametrize(("evidence", "state", "reference_status"), [
    ({"edition": 2023, "status": "verified", "source": "Synthetic selected-cell record"}, "study", "verified"),
    ({"edition": 2017, "status": "verified", "source": "Synthetic selected-cell record"}, "hold", "wrong_edition"),
    ({"edition": 2023, "status": "verified", "source": ""}, "hold", "unverified"),
    ({"edition": 2023, "status": "machine_checked", "source": "Synthetic record"}, "hold", "unverified"),
    (None, "hold", "unverified"),
])
def test_native_method_requires_edition_matched_evidence(monkeypatch, evidence, state, reference_status):
    def calculator(inputs):
        result = Result("edition-policy-test", "Synthetic table check", inputs, {"value": 20})
        result.use_table("ampacity_cu", edition=2023)
        result.edition_table_evidence["ampacity_cu"] = evidence
        result.check("Numeric comparison", True, "20 A against 16 A")
        return result

    monkeypatch.setitem(REGISTRY, "edition-policy-test", {"fn": calculator, "example": {}, "method_edition": 2023})
    result = run("edition-policy-test", {"nec_edition": 2023})
    assert result.code_basis["state"] == state
    assert result.edition_table_evidence["ampacity_cu"]["status"] == reference_status
    assert result.checks[0].passed == (state != "hold")


def test_native_method_cannot_use_a_declared_2017_row_for_2023(monkeypatch):
    def calculator(inputs):
        result = Result("edition-policy-test", "Synthetic table check", inputs, {"value": 20})
        result.use_table("ampacity_cu", edition=2017)
        result.check("Numeric comparison", True, "20 A against 16 A")
        return result

    monkeypatch.setitem(REGISTRY, "edition-policy-test", {"fn": calculator, "example": {}, "method_edition": 2023})
    result = run("edition-policy-test", {"nec_edition": 2023})
    assert result.code_basis["state"] == "hold"
    assert result.edition_table_evidence["ampacity_cu"]["status"] == "wrong_edition"
    assert not result.checks[0].passed


@pytest.mark.parametrize(("extra", "edition"), [
    ({}, 2023),
    ({"jurisdiction": "chicago"}, 2017),
    ({"jurisdiction": "naperville", "permit_date": "2026-03-31"}, 2017),
    ({"jurisdiction": "naperville", "permit_date": "2026-04-01"}, 2023),
    ({"jurisdiction": "naperville"}, 2023),
    ({"jurisdiction": "glen ellyn"}, 2017),
    ({"jurisdiction": "itasca"}, 2017),
    ({"jurisdiction": "wheaton"}, 2023),
    ({"jurisdiction": "oakbrook terrace"}, 2023),
    ({"jurisdiction": "unincorporated dupage", "permit_date": "2026-12-31"}, 2023),
    ({"nec_edition": 2017}, 2017),
    ({"nec_edition": "2023"}, 2023),
    ({"nec_edition": 2020}, 2023),
])
def test_each_job_runs_the_tables_of_its_edition(extra, edition):
    """The 2023 default, 2017 only where the job's city is on 2017; a 2020 town runs 2023 tables and holds."""
    from ohmni_calc import tables
    result = _wire_study(**extra)
    assert result.table_edition == edition
    assert result.code_basis["table_edition"] == edition
    assert result.code_basis["table_edition_reason"] in result.worksheet()
    assert (f"Checked against the printed {edition} NEC on " in result.worksheet()
            or f"Checked against the printed {edition} NEC only, on " in result.worksheet())
    assert tables.active_edition() == tables.DEFAULT_EDITION
    adopted = result.code_basis.get("adopted_edition") or result.code_basis.get("requested_edition")
    if adopted in (2020, 2026):
        assert result.code_basis["state"] == "hold"
        assert "keys NEC 2017 and 2023 tables only" in result.code_basis["table_edition_reason"]
    if not extra:
        assert result.code_basis["state"] == "study"
        assert result.code_basis["table_edition_reason"] == "NEC 2023, the default: no jurisdiction was given."


# Review finding 5 (2026-12-10): a job on an edition this pack does not key (a 2020 town, nec_edition 2020), or
# whose edition is not settled (Naperville or unincorporated DuPage with no permit date), is worked on the 2017
# and the 2023 tables, and the stricter of the two is shown, never the more permissive one.
HELD = [{"jurisdiction": "oakbrook terrace"}, {"nec_edition": 2020}, {"jurisdiction": "naperville"},
        {"jurisdiction": "unincorporated dupage"}]
DIFFER = "NEC 2017 and 2023 differ on this job"


def _state(result, name):
    found = [c.state for c in result.checks if c.name == name]
    assert len(found) == 1, (name, [c.name for c in result.checks])
    return found[0]


@pytest.mark.parametrize("where", HELD)
def test_held_editions_show_the_stricter_rooftop_result(where):
    # EMT in sun 0.8 in above the roof: NEC 2023 (under 3/4 in) adds nothing, 30 x 0.913 x 0.80 = 21.9 A, carries
    # 16 A continuous on 20 A; NEC 2017 (under 7/8 in) adds 33 C, 30 x 0.532 x 0.80 = 12.8 A, fails.
    job = {"material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 40, "ccc": 6, "load_amps": 16,
           "continuous": True, "device_amps": 20, "nipple": "no", "wet_location": "no",
           "rooftop_in_sun": "yes", "height_above_roof_in": 0.8}
    result = run("wire-derating", job | where)
    assert _state(result, "Condition 2: the actual load against the derated ampacity") == "fail"
    assert _state(result, "The wire is protected by the 20 A device") == "fail"
    assert result.answer["derated"].startswith("On the NEC 2017 tables: 30 x 0.532 x 0.80 = 12.8 A")
    assert "does not carry it" in result.answer["the load"].split("On the NEC 2023")[0]
    assert "NEC edition" in result.answer
    assert _state(result, DIFFER) in ("marginal", "hold")
    assert "worked on both the NEC 2017 and the NEC 2023 tables" in " ".join(result.warnings)
    assert "Every item is also worked on the NEC 2017 tables" in result.code_basis["table_edition_reason"]
    assert result.code_basis["edition_held"] is True
    # On the default 2023 run the same job passes, and on 2017 it fails: nothing is merged there.
    plain = run("wire-derating", job)
    assert all(c.state == "pass" for c in plain.checks)
    assert "edition_held" not in plain.code_basis
    assert not any(c.name == DIFFER for c in plain.checks)


@pytest.mark.parametrize("where", HELD)
def test_held_editions_never_pass_the_changed_items_alone(where):
    # NMC in a wet location: permitted in 2023, refused in 2017. Named, never a plain pass.
    nmc = {"material": "cu", "size": "12", "insulation": "NMC", "ambient_c": 40, "ccc": 2, "load_amps": 20,
           "continuous": False, "device_amps": 20, "rooftop_in_sun": False, "wet_location": True,
           "damp_location": False, "multi_outlet_receptacle_circuit": True}
    result = run("wire-derating", nmc | where)
    assert "334.10(B)(1)" in next(c.detail for c in result.checks if c.name == DIFFER)
    assert not any(c.state == "pass" for c in result.checks)
    # 5 inch EMT: in the 2023 Chapter 9 Table 4, not in 2017's.
    fill = {"conduit_type": "EMT", "trade_size": "5", "nipple": False,
            "conductors": [{"size": "500", "count": 11, "insulation": "THHN"}]}
    result = run("conduit-fill", fill | where)
    assert "EMT is not made in 5 inch" in next(c.detail for c in result.checks if c.name == DIFFER)
    assert not any(c.state == "pass" for c in result.checks)
    # Aluminum equipment ground at 6000 A: 1250 kcmil (2023), 1200 kcmil (2017). Both named.
    result = run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no"} | where)
    differ = next(c.detail for c in result.checks if c.name == DIFFER)
    assert "1250 kcmil Al" in differ and "1200 kcmil Al" in differ
    assert result.answer["equipment ground"].startswith("1250 kcmil Al")
    # A 10 A device that is not on a receptacle circuit: a 10 A breaker or fuse in 2023, a fuse only in 2017.
    ten = {"material": "cu", "size": "14", "insulation": "THHN", "ambient_c": 30, "ccc": 3, "nipple": "no",
           "rooftop_in_sun": "no", "wet_location": "no", "device_amps": 10, "multi_outlet_receptacle_circuit": "no",
           "load_amps": 8, "continuous": "no"}
    result = run("wire-derating", ten | where)
    assert "10 A fuse" in next(c.detail for c in result.checks if c.name == DIFFER)
    assert not any(c.state == "pass" for c in result.checks)
    # On a receptacle circuit it fails in both editions, so it fails here.
    result = run("wire-derating", ten | where | {"multi_outlet_receptacle_circuit": "yes"})
    assert _state(result, "A 10 A device on a multi-outlet receptacle circuit") == "fail"


def test_keyed_editions_are_not_worked_twice():
    for where in ({}, {"nec_edition": 2017}, {"jurisdiction": "chicago"}, {"jurisdiction": "glen ellyn"},
                  {"jurisdiction": "naperville", "permit_date": "2026-05-01"}):
        result = _wire_study(**where)
        assert "edition_held" not in result.code_basis, where
        assert not any("worked on both" in w for w in result.warnings), where


# Review finding 6 (2026-12-10): an edition named in jurisdiction is not said to be "as asked (nec_edition)".
@pytest.mark.parametrize(("where", "edition"), [("2017", 2017), ("NEC 2017", 2017), ("nec 2023", 2023),
                                               ("2023 NEC", 2023)])
def test_edition_named_in_jurisdiction_says_so(where, edition):
    result = _wire_study(jurisdiction=where)
    assert result.table_edition == edition
    assert result.code_basis["table_edition_reason"] == f"NEC {edition}, as named in jurisdiction."
    assert "nec_edition" not in result.code_basis["table_edition_reason"]
    assert "edition_named_in" not in result.code_basis
    asked = _wire_study(nec_edition=edition)
    assert asked.code_basis["table_edition_reason"] == f"NEC {edition}, as asked (nec_edition)."
    both = _wire_study(nec_edition=edition, jurisdiction=where)
    assert both.code_basis["table_edition_reason"] == f"NEC {edition}, as asked (nec_edition)."


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_held_example_names_no_difference_from_wording_alone(name):
    # Fresh-eyes review, 2026-12-10: a held job is worked on both editions and every answer line that differs is
    # named. A line that differs only in edition wording (the transformer's "2017 list" note did) must not turn the
    # job MARGINAL. On the built-in examples the two editions agree.
    job = {k: v for k, v in json.loads(json.dumps(REGISTRY[name]["example"])).items()
           if k not in ("jurisdiction", "nec_edition", "permit_date")}
    try:
        result = run(name, dict(job, jurisdiction="oakbrook terrace"))
    except ValueError:
        pytest.skip("not a town run")
    assert "NEC 2017 and 2023 differ on this job" not in {c.name for c in result.checks}


@pytest.mark.parametrize(("extra", "words"), [
    ({}, "the 2020 and later count is used here"),
    ({"nec_edition": 2017}, "the 2017 count is used here"),
    ({"jurisdiction": "naperville"}, "both counts are worked here"),
])
def test_box_fill_says_which_ground_count_it_used(extra, words):
    # The box-fill note used to say "the pack's tables are keyed to the 2017 NEC" on every run, 2023 ones included.
    job = {k: v for k, v in REGISTRY["box-fill"]["example"].items() if k not in ("nec_edition", "jurisdiction")}
    job.update(extra)
    result = run("box-fill", job)
    text = " ".join(result.warnings)
    assert words in text
    assert "keyed to the 2017 NEC" not in text


@pytest.mark.parametrize("arg", ["2020", "nec"])
def test_tables_command_refuses_an_edition_it_does_not_key(arg, capsys):
    from ohmni_calc.__main__ import main
    assert main(["ohmni_calc", "tables", arg]) == 2
    assert "2017 or 2023" in capsys.readouterr().out


def test_a_withheld_conduit_fit_never_prints_none_on_the_worksheet():
    # Fuzzing (2026-12-18): a held edition (NEC 2026 is not keyed) withdraws "fits" (None in the JSON), and the
    # worksheet printed "fits: None".
    r = run("conduit-fill", dict(REGISTRY["conduit-fill"]["example"], nec_edition=2026))
    assert r.answer["fits"] is None
    text = r.worksheet()
    assert "fits: None" not in text
    assert "  fits: withheld while the code check is on hold" in text
