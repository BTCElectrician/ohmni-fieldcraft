"""Panel schedule rows become commercial-service-study load rows by arithmetic, never by reading load names."""

import copy

import pytest

import ohmni_calc
from ohmni_calc import REGISTRY

NAME = "panel-schedule-loads"


def row(circuit, phases, *, poles=1, continuous=False, nonlinear=False, category="none", **extra):
    entry = {"circuit_number": circuit, "load_name": f"LOAD {circuit}", "poles": poles,
             "continuous": continuous, "nonlinear": nonlinear, "demand_category": category,
             "source": f"Fictional sheet E-1 Panel P ckt {circuit}."}
    entry.update({f"phase_{p.lower()}": va for p, va in phases.items()}, **extra)
    return entry


def schedule(*rows, edition=2017):
    return {"nec_edition": edition, "line_to_line_voltage_v": "208", "line_to_neutral_voltage_v": "120",
            "system_basis": "ABC four-wire wye", "schedule_source": "fictional sheet E-1", "phase_load_unit": "VA",
            "panel_circuits": list(rows)}


def block(*rows, edition=2017):
    return ohmni_calc.run(NAME, schedule(*rows, edition=edition)).answer["commercial_service_study_input"]


def test_nonlinear_majority_counts_the_neutral_and_says_why():
    result = ohmni_calc.run(NAME, schedule(
        row("1", {"A": "2400"}, continuous=True, nonlinear=True),
        row("3", {"B": "2400"}, continuous=True, nonlinear=True),
        row("5", {"C": "2400"}, continuous=True, nonlinear=True),
        row("2", {"A": "1200"}),
    ))
    answer = result.answer
    assert answer["current_carrying_conductors"] == 4
    assert "more than half" in answer["current_carrying_conductors_reason"]
    assert "310.15(B)(5)(a) and (c)" in answer["current_carrying_conductors_reason"]
    assert answer["nonlinear_share"]["connected load"] == "85.7%"
    study = answer["commercial_service_study_input"]
    assert study["current_carrying_conductors"] == 4 and "neutral_exclusion_basis" not in study
    # 50% of each phase's nonlinear current, 2400 / 120 = 20 A; all of it taken as triplen in the neutral.
    assert study["phase_harmonic_bound_a"] == {"A": "10", "B": "10", "C": "10"}
    assert study["neutral_harmonic_bound_a"] == "30"
    # The block runs as-is through the study's four-conductor path.
    merged = dict(copy.deepcopy(REGISTRY["commercial-service-study"]["example"]), nec_edition=2017, **study)
    checks = {c.name: c.state for c in ohmni_calc.run("commercial-service-study", merged).checks}
    assert checks and "hold" not in checks.values()


def test_minor_nonlinear_share_does_not_erase_the_neutral_allowance():
    result = ohmni_calc.run(NAME, schedule(row("1", {"A": "9600"}, nonlinear=True), row("2", {"B": "10800"})))
    study = result.answer["commercial_service_study_input"]
    assert study["current_carrying_conductors"] == 3
    assert study["neutral_harmonic_bound_a"] == "40"
    assert "neutral_exclusion_basis" not in study
    assert any(c.state == "hold" and "Neutral exclusion" in c.name for c in result.checks)


def test_linear_schedule_keeps_zero_harmonic_allowance():
    study = block(row("1", {"A": "1000"}, continuous=True), row("2", {"B": "3000"}))
    assert study["current_carrying_conductors"] == 3
    assert study["neutral_harmonic_bound_a"] == "0"
    assert "not the major portion" in study["neutral_exclusion_basis"]


def test_line_to_line_row_takes_its_connection_from_the_printed_phases():
    study = block(row("2,4", {"B": "1140", "C": "1140"}, poles=2, continuous=True))
    assert study["loads"] == [{"connection": "B-C", "apparent_va": "2280", "power_factor": "1",
                               "reactive_direction": "unity", "classification": "continuous",
                               "source": "Fictional sheet E-1 Panel P ckt 2,4."}]
    c_a = block(row("1,3", {"A": "500", "C": "500"}, poles=2))
    assert c_a["loads"][0]["connection"] == "C-A"


def test_three_pole_row_becomes_three_equal_line_to_line_legs():
    study = block(row("7,9,11", {"A": "3000", "B": "3000", "C": "3000"}, poles=3, continuous=True))
    assert [(r["connection"], r["apparent_va"]) for r in study["loads"]] == [
        ("A-B", "3000"), ("B-C", "3000"), ("C-A", "3000")]


@pytest.mark.parametrize(("rows", "words"), [
    ((row("1,3", {"A": "500", "C": "600"}, poles=2),), "different load on its phases"),
    ((row("1", {"A": "500", "B": "500"}),), "has 1 pole"),
    ((row("1,3", {"A": "500"}, poles=2),), "has 2 pole"),
])
def test_rows_that_do_not_fit_their_poles_are_refused(rows, words):
    with pytest.raises(ValueError, match=words):
        ohmni_calc.run(NAME, schedule(*rows))


def test_receptacles_over_10_kva_take_the_demand_table_in_proportion():
    result = ohmni_calc.run(NAME, schedule(
        row("2", {"A": "9000"}, category="receptacle"),
        row("4", {"B": "6000"}, category="receptacle"),
        row("1", {"C": "1000"}),
    ))
    answer = result.answer
    # 10,000 VA at 100% plus 5,000 VA at 50% = 12,500 VA, a factor of 5/6 on each receptacle row.
    assert answer["receptacle_connected_va"] == "15000" and answer["receptacle_demand_va"] == "12500"
    loads = answer["commercial_service_study_input"]["loads"]
    assert [r["apparent_va"] for r in loads] == ["7500", "5000", "1000"]
    assert "Receptacle demand applied" in loads[0]["source"] and "Table 220.44" in loads[0]["source"]
    assert "Receptacle demand applied" not in loads[2]["source"]
    assert answer["demand_va_by_phase"] == {"A": "7500", "B": "5000", "C": "1000"}


def test_2023_cites_its_own_numbering():
    result = ohmni_calc.run(NAME, schedule(row("2", {"A": "12000"}, category="receptacle"), edition=2023))
    study = result.answer["commercial_service_study_input"]
    assert study["load_basis_edition"] == 2023
    assert "Table 220.47" in study["load_basis"] and "Table 220.44" not in study["load_basis"]
    assert "310.15(E)(1) and (3)" in result.answer["current_carrying_conductors_reason"]


@pytest.mark.parametrize("missing", ["continuous", "nonlinear", "demand_category"])
def test_loaded_row_without_the_readers_marks_is_refused(missing):
    entry = row("5", {"C": "600"})
    del entry[missing]
    with pytest.raises(ValueError, match=f"missing {missing}.*does not guess these from the load name"):
        ohmni_calc.run(NAME, schedule(row("1", {"A": "600"}), entry))


def test_continuous_receptacle_is_refused_rather_than_demand_factored():
    with pytest.raises(ValueError, match="both continuous and receptacle"):
        ohmni_calc.run(NAME, schedule(row("2", {"A": "1800"}, continuous=True, category="receptacle")))


def test_spares_need_no_marks_and_are_left_out():
    spare = {"circuit_number": "13", "load_name": "SPARE", "poles": 1, "trip": "20"}
    result = ohmni_calc.run(NAME, schedule(row("1", {"A": "600"}), spare))
    assert result.answer["study_load_rows"] == 1
    assert any("SPARE" in step.result for step in result.steps)


@pytest.mark.parametrize(("index", "label"), [(0, "ckt 1 SALES LTG"), (3, "ckt 7,9,11 RTU-1")])
def test_active_circuit_with_all_phase_cells_missing_cannot_establish_demand(index, label):
    data = copy.deepcopy(REGISTRY[NAME]["example"])
    entry = data["panel_circuits"][index]
    for phase in "abc":
        entry.pop(f"phase_{phase}", None)
    with pytest.raises(ValueError, match=f"{label}.*no printed phase load"):
        ohmni_calc.run(NAME, data)


def test_blank_cells_are_not_a_printed_zero():
    active = row("1", {"A": "600"})
    other = row("3", {"A": None, "B": ""})
    with pytest.raises(ValueError, match="ckt 3.*no printed phase load"):
        block(active, other)
    other["phase_b"] = 0
    assert block(active, other)["load_basis_established"] is False
    other["no_load_basis"] = "Fictional demolition plan E-1 confirms the load was removed."
    assert block(active, other) == block(active)


def test_misspelled_mark_stops_the_run():
    entry = row("1", {"A": "600"})
    entry["continous"] = entry.pop("continuous")
    with pytest.raises(ValueError, match="continuous"):
        ohmni_calc.run(NAME, schedule(entry))


def test_kva_schedule_converts_exactly():
    data = schedule(row("1", {"A": "0.744"}))
    data["phase_load_unit"] = "kVA"
    assert ohmni_calc.run(NAME, data).answer["commercial_service_study_input"]["loads"][0]["apparent_va"] == "744"


def test_unsupported_edition_holds_instead_of_guessing_the_rules():
    result = ohmni_calc.run(NAME, schedule(row("1", {"A": "600"}), edition=2020))
    assert [c.state for c in result.checks] == ["hold"]
    assert "commercial_service_study_input" not in result.answer


def test_demand_rounds_once_per_electrical_group_before_service_handoff():
    from fractions import Fraction

    study = block(*(row(str(k), {"A": str(va)}, category="receptacle")
                    for k, va in ((1, 5000), (7, 5000), (13, 4000))))
    assert sum(Fraction(r["apparent_va"]) for r in study["loads"]) == 12000
    merged = {**REGISTRY["commercial-service-study"]["example"], **study, "nec_edition": 2017,
              "phase_conductor_size": "3", "neutral_conductor_size": "3",
              "service_device_a": "100", "service_equipment_limit_a": "100"}
    result = ohmni_calc.run("commercial-service-study", merged)
    assert float(result.answer["phase_pre_adjustment_floors_a"]["A"]) == 100
    assert not any(c.state == "fail" for c in result.checks)


def test_citation_rewrite_cannot_change_a_numeric_payload_or_its_source():
    entry = row("2", {"B": "1210.63"}, source="Panel 210.63, room E")
    study = block(entry, edition=2023)
    assert study["loads"][0]["apparent_va"] == "1210.63"
    assert study["loads"][0]["source"] == "Panel 210.63, room E"
    assert block(row("1", {"A": "210.63"}), edition=2023)["loads"][0]["apparent_va"] == "210.63"
