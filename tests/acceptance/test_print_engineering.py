"""Cross-checks from fictional reconstructions of field review failures."""

import pytest

from ohmni_fieldcraft.services.tools import TOOLS, run


def study(tool, inputs):
    envelope = run(tool, inputs)
    assert envelope.status == "completed", envelope.explanation
    return envelope.data


def test_identical_diameters_with_different_areas_are_order_independent():
    supplied = {"size": "14", "count": 12, "insulation": "THHN", "od_in": 0.116}
    bare = {"size": "10", "count": 1, "insulation": "bare"}
    for rows in ([supplied, bare], [bare, supplied]):
        answer = study("conduit-fill", {"conduit_type": "IMC", "trade_size": "1/2", "conductors": rows})["answer"]
        assert (answer["fill"], answer["fits"]) == ("40.4%", "no")


@pytest.mark.parametrize("job", [{"jurisdiction": "Naperville"}, {"nec_edition": 2020}])
def test_provisional_comparison_cannot_recommend_a_pipe(job):
    result = study("conduit-fill", {**job, "conduit_type": "EMT", "trade_size": "5", "nipple": False,
                                    "conductors": [{"size": "500", "count": 11, "insulation": "THHN"}]})
    assert result["edition_basis"]["state"] == "hold"
    assert result["answer"]["fits"] is None
    assert result["answer"]["smallest pipe that works"].startswith("Provisional")


def test_unresolved_profile_does_not_bypass_stricter_comparison():
    data = study("wire-derating", {
        "material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 40, "ccc": 6,
        "load_amps": 16, "continuous": True, "device_amps": 20, "nipple": "no", "wet_location": "no",
        "rooftop_in_sun": "yes", "height_above_roof_in": 0.8, "nec_edition": 2020, "job_code": {},
    })
    assert data["edition_basis"]["state"] == "hold"
    assert "2017" in data["answer"]["usable ampacity"] and "12.8 A" in data["answer"]["usable ampacity"]
    assert sum(check["state"] == "fail" for check in data["checks"]) >= 2


@pytest.mark.parametrize(("marking", "device"), [
    ("MAX FUSE - NO HACR BREAKER", "HACR breaker"), ("MAX FUSE NO CKT BRKR", "HACR breaker"),
    ("HACR BREAKER ONLY", "fuse"), ("ONLY HACR BREAKER", "fuse"),
])
def test_explicit_marking_wins_over_permissive_words(marking, device):
    data = study("hvac-equipment", {**TOOLS["hvac-equipment"].example, "mocp_marking": marking, "device_type": device})
    assert any(c["state"] == "fail" and "plate" in c["name"] for c in data["checks"])


def test_fan_only_motors_also_constrain_disconnect():
    data = study("hvac-equipment", {**TOOLS["hvac-equipment"].example, "unit_type": "air handler", "mca": 31.5,
                                   "fan_amps": [14, 14], "disconnect_fla": 28, "disconnect_lra": 162,
                                   "disconnect_amps": 30, "disconnect_hp": 25})
    assert any(c["state"] == "marginal" and "disconnect" in c["name"] for c in data["checks"])


def test_explicit_class_cc_cannot_inflate_feeder_device():
    data = study("motor-feeder", {
        "volts": 460, "phase": 3, "material": "cu", "feeder_device": "breaker", "device_amps": 70,
        "motors": [{"hp": 15, "motor_type": "squirrel cage", "branch_device": "Class CC"},
                   {"hp": 5, "motor_type": "squirrel cage", "branch_device": "breaker"}],
    })
    assert data["answer"]["feeder breaker"].startswith("35 A")
    assert any(c["state"] == "fail" for c in data["checks"])


def test_reduced_parallel_neutral_has_its_own_size_check():
    job = {"system": "120/240", "volts": 240, "leg_a_amps": 160, "leg_b_amps": 0, "size": "1/0",
           "neutral_size": "3", "material": "cu", "conduit": "pvc", "sets": 2, "length_ft": 100, "power_factor": 1}
    data = study("voltage-drop", job)
    assert any("Parallel neutral" in c["name"] and c["state"] == "fail" for c in data["checks"])
    revised = study("voltage-drop", {**job, "neutral_size": "1/0"})
    assert "parallel neutral" not in revised["answer"]


def test_one_loaded_leg_recommendation_matches_two_wire_drop():
    base = {**TOOLS["voltage-drop"].example, "size": "500", "power_factor": 1, "length_ft": 390}
    split = {**base, "system": "120/240", "volts": 240, "leg_a_amps": 200, "leg_b_amps": 0, "neutral_size": "500"}
    split.pop("amps")
    data = study("voltage-drop", split)
    assert data["answer"]["smallest copper for the drop alone"] == "750 kcmil"
    single = study("voltage-drop", {**base, "system": 1, "volts": 120, "amps": 200})
    assert single["answer"]["voltage drop"].split(" V")[0] == data["answer"]["voltage drop"].split(" V")[0]


@pytest.mark.parametrize(("amps", "size"), [(450, "750"), (420, "600")])
def test_combined_recommendation_requires_an_impedance_row(amps, size):
    data = study("voltage-drop", {**TOOLS["voltage-drop"].example, "amps": amps, "size": "600", "length_ft": 390})
    assert data["answer"]["smallest copper for the drop and the amps"].startswith(size + " kcmil")


def test_bond_handoff_names_the_supplied_secondary_instead_of_a_smaller_candidate():
    data = study("transformer", {"kva": 50, "primary_volts": 480, "secondary_volts": 208, "phase": 3,
                                "material": "cu", "terminals_marked_75c": True, "secondary_conductor_size": "4/0",
                                "secondary_sets": 1, "secondary_device_amps": 175})
    assert any('secondary_conductor_size "4/0", secondary_sets 1' in warning for warning in data["warnings"])


def test_repeated_equal_va_are_exact_at_the_neutral_limit():
    template = TOOLS["commercial-unbalanced-2023"].example
    inputs = {**template, "phase_harmonic_allowance_a": dict.fromkeys("ABC", "0"),
              "loads": [{**template["loads"][1], "label": f"L-{i}", "connection": "A-N", "apparent_va": "3200"}
                        for i in range(3)],
              "neutral_candidate": {**template["neutral_candidate"], "code_minimum_required_a": "0",
                                    "harmonic_allowance_a": "0", "base_ampacity_a": "80",
                                    "adjustment_base_ampacity_a": "80", "temperature_factor": "1",
                                    "conductor_count_factor": "1"}}
    values = study("commercial-unbalanced-2023", inputs)["values"]
    assert float(values["neutral_comparison_required_a"]) == 80
    assert values["neutral_base_below_requirement"] is values["neutral_adjusted_below_requirement"] is False
    inputs["loads"][0]["apparent_va"] = "3200.01"
    assert study("commercial-unbalanced-2023", inputs)["values"]["neutral_base_below_requirement"] is True


def test_recommended_box_marks_survive_reentry_as_measured_centers():
    import re

    row = {"trade_size": "1-1/4", "count": 2}
    job = {"pull": "u", "walls": {"west": [row]}, "box_length_in": 12, "box_width_in": 14}
    placement = study("pull-box", job)["answer"]["where the pipes sit"]
    marks = re.findall('center ([^"]+)"', placement)
    assert len(marks) == 2
    row["positions_in"] = marks
    assert "big enough" in study("pull-box", job)["answer"]["box"]


def test_multipole_schedule_split_does_not_become_winding_current():
    job = {"phase": 3, "kva": 75, "primary_volts": 480, "secondary_volts": 208, "material": "cu",
           "phase_loads_kva": [19, 12, 18.1], "load_continuous": "no", "multipole_loads": True}
    result = study("transformer", job)
    assert any("winding" in x["name"].lower() and x["state"] == "hold" for x in result["checks"])
    assert "158.2 A" not in str(result["answer"])


def test_larger_od_cannot_unlock_rounding_by_aliasing_printed_areas():
    insulated = {"size": "14", "count": 12, "insulation": "THHN", "od_in": 0.116}
    bare = {"size": "10", "count": 1, "insulation": "bare", "od_in": 0.1162}
    for rows in ([insulated, bare], [bare, insulated]):
        answer = study("conduit-fill", {"conduit_type": "IMC", "trade_size": "1/2", "conductors": rows})["answer"]
        assert (answer["fill"], answer["fits"]) == ("40.4%", "no")


@pytest.mark.parametrize(("marking", "device", "expected"), [
    ("HACR BREAKER ONLY", "breaker", "marginal"), ("HACR BREAKER ONLY", "HACR breaker", "pass"),
    ("MAX FUSE - HACR BREAKER NOT PERMITTED", "HACR breaker", "fail"),
])
def test_breaker_qualifier_survives_marking_parse(marking, device, expected):
    data = study("hvac-equipment", {**TOOLS["hvac-equipment"].example, "mocp_marking": marking, "device_type": device})
    assert any(c["state"] == expected and "plate's kind" in c["name"] for c in data["checks"])


def test_full_neutral_in_proposed_split_run_also_has_to_carry_the_current():
    job = {"system": "120/240", "volts": 240, "leg_a_amps": 200, "leg_b_amps": 200,
           "leg_a_power_factor": 1, "leg_b_power_factor": 0.4, "length_ft": 50, "material": "cu",
           "conduit": "steel", "size": "3/0", "neutral_size": "3/0"}
    data = study("voltage-drop", job)
    assert any(c["state"] == "fail" and "neutral" in c["name"].lower() for c in data["checks"])
    for metal, material, size in (("copper", "cu", "4/0"), ("aluminum", "al", "300")):
        key = f"smallest {metal} for the drop and the amps"
        assert data["answer"][key].startswith(size)
        revised = study("voltage-drop", {**job, "material": material, "size": size, "neutral_size": size})
        assert not any(c["state"] == "fail" for c in revised["checks"])


def test_stacked_openings_check_clearance_even_with_different_pull_pairs():
    job = {"pull": "angle", "box_length_in": 18, "box_width_in": 18, "row_spacing_in": 1,
           "walls": {"west": [{"trade_size": "2", "count": 1, "row": i, "positions_in": [14]} for i in (1, 2)],
                     "north": {"trade_size": "2", "count": 1, "positions_in": [14]}},
           "pairs": [["west 1", "north 1"], ["west 2", "north 1"]]}
    failed = study("pull-box", job)
    assert "too small" in failed["answer"]["box"]
    assert "one layout that works" not in str(failed)
    assert "where the pipes sit" not in failed["answer"]
    valid = study("pull-box", {**job, "row_spacing_in": 4})
    assert "big enough" in valid["answer"]["box"]
