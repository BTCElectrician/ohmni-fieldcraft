"""Independent examples for the Free installation methods."""
import math
import re

import pytest

from ohmni_calc import REGISTRY, run
from ohmni_calc.calc_conduit_fill import _geometry


def test_pulling_sidewall_uses_inside_radius():
    # Southwire E-10, E-20 and Table 9. Single #12, stated 120 lb incoming.
    # At 1/2-inch EMT's 0.622-inch bore, R_i = (4 - 0.622/2) / 12 ft.
    # W * R is under 0.01 lb here, so the capstan expression yields the exact
    # displayed result to the nearest lb/ft.
    r = run("pulling-tension", {
        "conductors": [{"size": "12", "count": 1, "material": "cu", "insulation": "THHN"}],
        "conduit_type": "EMT", "trade_size": "1/2", "attachment": "eye",
        "friction": 0.25, "feed_tension_lb": 120,
        "segments": [{"type": "bend", "angle_deg": 90, "radius_in": 4}],
    })
    # A centerline-only calculation gives 533 lb/ft. The inside-radius check gives 578.
    expected = round(120 * math.exp(math.pi / 8) * 12 / (4 - 0.622 / 2))
    assert expected == 578
    assert r.answer["worst sidewall"].startswith(f"{expected} lb/ft")


def test_pull_box_angle_calculates_wall_row_and_pair_separately():
    # NEC 314.28(A)(2): 6 x 3 + 3 = 21 along each axis, and 6 x 3 = 18 for the pairs.
    r = run("pull-box", REGISTRY["pull-box"]["example"])
    assert r.answer["code minimum"] == "21 long x 21 wide (in)"
    assert r.answer["between entries of the same conductor"] == "18 in minimum"


def test_box_fill_common_case_and_unsupported_terminal_block():
    data = REGISTRY["box-fill"]["example"]
    # 6 conductors + 2 for the yoke + 1 for both EGCs; 9 x 2.25 = 20.25 in³.
    r = run("box-fill", data)
    assert r.answer["box fill"].startswith("20.25 of 21 cu in")
    with pytest.raises(ValueError, match="terminal block assemblies"):
        run("box-fill", dict(data, terminal_blocks=[{"count": 1, "largest_conductor": "12"}]))


def test_conduit_fill_printed_area_and_nipple_limit():
    # 3 * 0.0133 in² / 0.304 in² for three #12 THHN in 1/2-inch EMT.
    data = {
        "conduit_type": "EMT", "trade_size": "1/2",
        "conductors": [{"size": "12", "count": 3, "insulation": "THHN"}],
    }
    full = run("conduit-fill", data)
    nipple = run("conduit-fill", dict(data, nipple=True))
    assert full.answer["fill"] == "13.1%"
    assert full.answer["limit"] == "40%"
    assert nipple.answer["limit"] == "60%"
    # Best known above the bore cannot establish impossibility.
    assert _geometry([1.0] * 14, 4.31, 14 / 4.31**2)[0] != "fail"


def test_offset_and_rack_use_distinct_geometry():
    # At 30°, a six-inch rise gives a 12-inch hypotenuse. The horizontal
    # projection is 6*sqrt(3). Shrink moves the mark by their difference.
    offset = run("offset-bend", REGISTRY["offset-bend"]["example"])
    assert offset.answer["distance between marks"] == '12"'
    assert offset.answer["parallel_rack_first_mark_in"] == pytest.approx(24 - 6 * math.sqrt(3))
    rack = run("parallel-rack", REGISTRY["parallel-rack"]["example"])
    assert rack.answer["shift per pipe"] == '9/16" (0.536 in)'
    coated = run("parallel-rack", dict(REGISTRY["parallel-rack"]["example"], conduit_type="PVC-coated RMC"))
    assert coated.answer["pipes clear each other"].startswith("MARGINAL")


def test_trapeze_symmetric_load_shares():
    r = run("trapeze-weight", {
        "raceways": [{"type": "EMT", "trade_size": "1", "position_in": 12, "conductors": []}],
        "hanger_spacing_ft": 8, "rods_per_hanger": 2, "rod_size": "1/2",
        "rod_spacing_in": 24, "strut": "single",
    })
    # Sum of moments about either support with all gravity loads at midspan.
    total = float(r.answer["worst hanger carries"].split()[0])
    both = r.answer["load on each rod"]
    left, right = [float(value) for value in re.findall(r"(\d+\.\d+) lb", both)[:2]]
    assert left == right
    assert left + right == pytest.approx(total, abs=0.11)


def test_lighting_reproduces_doe_fixture_example():
    # DOE 1993 Advanced Lighting Guidelines, Figure 2-2. Four fixtures at
    # 8700 lm, CU 0.51 and LLF 0.70 give 41.412 fc over 300 ft².
    r = run("lighting-layout", {
        "length_ft": 20, "width_ft": 15, "mounting_height_ft": 7, "target_fc": 40,
        "lumens": 8700, "cu": 0.51, "llf": 0.70, "spacing_criterion": 1.5,
    })
    assert r.answer["room cavity ratio"] == "4.08"
    assert r.answer["fixtures"].startswith("4 ")
    assert r.answer["delivers"].startswith("41.4 fc average")


def test_arc_flash_screen_boundary_and_reverse_conversion():
    # IEEE PES/IAS slide 18 (PDF page 9) uses the lower-voltage fault limit through 600 V inclusive.
    inputs = {"equipment": "demo", "phase": 3, "system_volts": 600, "bolted_fault_amps": 100000,
              "clearing_time_s": 12, "frequency_hz": 50}
    r = run("arc-flash-prep", inputs)
    assert any("12.000 s x 50 Hz = 600 cycles" in w for w in r.warnings)
    assert next(c for c in r.checks if "kA bolted fault" in c.name).state == "pass"
    over = run("arc-flash-prep", dict(inputs, system_volts=601))
    assert next(c for c in over.checks if "kA bolted fault" in c.name).state == "fail"
