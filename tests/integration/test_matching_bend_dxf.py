"""The optional matching-bend DXF. Skips cleanly when the drawings add-on (ezdxf) is not installed."""
import copy

import pytest

import ohmni_calc

ezdxf = pytest.importorskip("ezdxf")

from ohmni_fieldcraft.documents.matching_bend_dxf import (
    TITLE,
    export_matching_bend_dxf,
    main,
)


def _example():
    return copy.deepcopy(ohmni_calc.REGISTRY["matching-bend"]["example"])


def test_plan_has_layers_real_dimensions_and_a_title_block(tmp_path):
    path = export_matching_bend_dxf(_example(), tmp_path / "plan.dxf")
    doc = ezdxf.readfile(path)
    assert doc.header["$INSUNITS"] == 1          # inches
    assert len(doc.audit().errors) == 0
    msp = doc.modelspace()
    layers = {e.dxf.layer for e in msp}
    assert {"EXISTING", "EXISTING-CL", "NEW", "NEW-CL", "MARKS", "DIMS", "TITLE"} <= layers
    measured = sorted(round(d.get_measurement(), 3) for d in msp.query("DIMENSION"))
    # shot spacing, gap, centerline spacing, start mark, both radii: the worksheet's own numbers
    assert measured == [1.0, 1.809, 3.505, 11.495, 15.0, 36.0]
    texts = [e.dxf.text for e in msp.query("TEXT")]
    assert TITLE in texts
    assert TITLE.startswith("Ohmni Fieldcraft ") and TITLE.endswith(" matching bends")
    assert [t for t in texts if t in {str(n) for n in range(1, 11)}] == [str(n) for n in range(1, 11)]


def test_offset_and_command_line(tmp_path):
    import json
    inp = tmp_path / "input.json"
    inp.write_text(json.dumps(dict(_example(), angle=30, offset_depth_in=12)), encoding="utf-8")
    out = tmp_path / "offset.dxf"
    assert main(["--input", str(inp), "--output", str(out)]) == 0
    texts = [e.dxf.text for e in ezdxf.readfile(out).modelspace().query("TEXT")]
    assert "mark 1" in texts and "mark 2" in texts


def test_bad_input_is_refused_in_words(tmp_path, capsys):
    import json
    inp = tmp_path / "input.json"
    inp.write_text(json.dumps(dict(_example(), gap_in=None)), encoding="utf-8")
    assert main(["--input", str(inp), "--output", str(tmp_path / "x.dxf")]) == 2
    assert "gap_in" in capsys.readouterr().err


def _layout(**changes):
    return ohmni_calc.run("matching-bend", dict(_example(), **changes))._layout


def _plan(tmp_path, name, **changes):
    return ezdxf.readfile(export_matching_bend_dxf(dict(_example(), **changes), tmp_path / f"{name}.dxf"))


def test_a_dimension_drawn_later_in_cad_reads_true_inches(tmp_path):
    # ezdxf's stock styles scale dimension text by 100 (a metric setup): every style here, and the header, read 1:1
    doc = _plan(tmp_path, "plan")
    assert doc.header["$DIMLFAC"] == 1.0 and doc.header["$MEASUREMENT"] == 0
    assert all(ds.dxf.get("dimlfac", 1.0) == 1.0 for ds in doc.dimstyles)
    assert not [ds.dxf.name for ds in doc.dimstyles if ds.dxf.name.startswith("EZ_M_")]
    assert doc.styles.get("Standard").dxf.font == "arial.ttf"   # carries the title's dash, unlike txt.shx
    msp = doc.modelspace()
    dim = msp.add_linear_dim(base=(0, -100), p1=(0, -100), p2=(10, -100), dimstyle="EZDXF")
    dim.render()
    words = [e.text for e in dim.dimension.get_geometry_block().query("MTEXT")]
    assert words == ["10"]


def test_the_drawing_opens_zoomed_to_itself(tmp_path):
    from ezdxf import bbox
    doc = _plan(tmp_path, "plan")
    drawn = bbox.extents(doc.modelspace())
    lo, hi = doc.header["$EXTMIN"], doc.header["$EXTMAX"]
    assert max(abs(v) for v in (*lo, *hi)) < 1e6           # not the 1e20 "never set" placeholder
    assert lo[0] <= drawn.extmin.x + 1e-6 and lo[1] <= drawn.extmin.y + 1e-6
    assert hi[0] >= drawn.extmax.x - 1e-6 and hi[1] >= drawn.extmax.y - 1e-6
    view = doc.viewports.get("*Active")[0]
    cx, cy = view.dxf.center[0], view.dxf.center[1]
    assert lo[0] < cx < hi[0] and lo[1] < cy < hi[1]
    assert drawn.size.y <= view.dxf.height <= 2 * drawn.size.y


@pytest.mark.parametrize("side", ["inside", "outside"])
def test_radius_lines_meet_the_bend_between_shot_marks(tmp_path, side):
    lay = _layout(side=side)
    per = lay["angle"] / lay["shots"]
    corners = [-90 + per * (k - 0.5) for k in range(1, lay["shots"] + 1)]
    msp = _plan(tmp_path, side, side=side).modelspace()
    radii = [d for d in msp.query("DIMENSION") if d.dimtype == 4]
    assert sorted(round(d.get_measurement(), 3) for d in radii) == sorted(round(r, 3) for r in (lay["r_e"], lay["r_n"]))
    import math
    # the new pipe's radius points at its own bend, which carries the shot marks
    for d in [d for d in radii if math.isclose(d.get_measurement(), lay["r_n"], abs_tol=1e-6)]:
        c, p = d.dxf.defpoint, d.dxf.defpoint4
        ang = math.degrees(math.atan2(p[1] - c[1], p[0] - c[0]))
        assert min(abs(ang - a) for a in corners) >= per / 4, (side, d.get_measurement(), ang)


def _clearance(msp, point):
    """Distance from a point to the nearest pipe wall line or arc, negative inside a pipe (between its walls)."""
    import math
    best = math.inf
    for e in msp.query("LINE ARC[layer=='EXISTING' | layer=='NEW']"):
        if e.dxftype() == "LINE":
            (ax, ay), (bx, by) = tuple(e.dxf.start)[:2], tuple(e.dxf.end)[:2]
            t = max(0.0, min(1.0, ((point[0] - ax) * (bx - ax) + (point[1] - ay) * (by - ay))
                             / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-12)))
            dist = math.dist(point, (ax + t * (bx - ax), ay + t * (by - ay)))
        else:
            cx, cy = tuple(e.dxf.center)[:2]
            ang = math.degrees(math.atan2(point[1] - cy, point[0] - cx)) % 360
            s, f = e.dxf.start_angle % 360, e.dxf.end_angle % 360
            inside = (s <= ang <= f) if s <= f else (ang >= s or ang <= f)
            if inside:
                dist = abs(math.dist(point, (cx, cy)) - e.dxf.radius)
            else:
                dist = min(math.dist(point, (cx + e.dxf.radius * math.cos(math.radians(a)),
                                             cy + e.dxf.radius * math.sin(math.radians(a))))
                           for a in (e.dxf.start_angle, e.dxf.end_angle))
        best = min(best, dist)
    return best


def _inside_a_pipe(msp, point, lay):
    """True when the point lies between one pipe's walls: within half its diameter of its centerline."""
    import math
    for layer, half in (("EXISTING-CL", lay["od_e"] / 2), ("NEW-CL", lay["od_n"] / 2)):
        for e in msp.query(f"LINE ARC[layer=='{layer}']"):
            if e.dxftype() == "LINE":
                (ax, ay), (bx, by) = tuple(e.dxf.start)[:2], tuple(e.dxf.end)[:2]
                t = max(0.0, min(1.0, ((point[0] - ax) * (bx - ax) + (point[1] - ay) * (by - ay))
                                 / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-12)))
                if math.dist(point, (ax + t * (bx - ax), ay + t * (by - ay))) < half:
                    return True
            else:
                cx, cy = tuple(e.dxf.center)[:2]
                ang = math.degrees(math.atan2(point[1] - cy, point[0] - cx)) % 360
                s, f = e.dxf.start_angle % 360, e.dxf.end_angle % 360
                on = (s <= ang <= f) if s <= f else (ang >= s or ang <= f)
                if on and abs(math.dist(point, (cx, cy)) - e.dxf.radius) < half:
                    return True
    return False


@pytest.mark.parametrize("changes", [
    {}, {"side": "outside"}, {"existing_shots": 6, "existing_shoe_radius_in": 13},
    {"angle": 30, "offset_depth_in": 12}, {"angle": 45, "offset_depth_in": 14, "side": "outside"},
], ids=["inside", "outside", "existing-shots", "offset", "offset-outside"])
def test_numbers_and_labels_sit_off_the_pipes(tmp_path, changes):
    # Shot numbers, mark names and every dimension's number stay clear of both pipes' walls and never sit on a pipe.
    lay = _layout(**changes)
    msp = _plan(tmp_path, "plan", **changes).modelspace()
    spots = [(e.dxf.text, tuple(e.dxf.align_point)[:2] if e.dxf.hasattr("align_point") else tuple(e.dxf.insert)[:2])
             for e in msp.query("TEXT[layer=='MARKS']")]
    spots += [(f"dim {d.get_measurement():.3f}", tuple(d.dxf.text_midpoint)[:2]) for d in msp.query("DIMENSION")]
    assert len(spots) > 3
    for words, at in spots:
        assert not _inside_a_pipe(msp, at, lay), (words, at)
        assert _clearance(msp, at) >= 0.15, (words, at)


@pytest.mark.parametrize("changes", [
    {"angle": 30, "offset_depth_in": 12}, {"angle": 45, "offset_depth_in": 14, "side": "outside"},
])
def test_offset_carries_the_distance_between_its_marks(tmp_path, changes):
    lay = _layout(**changes)
    m1, m2 = lay["marks"]
    msp = _plan(tmp_path, "offset", **changes).modelspace()
    assert round(m2 - m1, 3) in [round(d.get_measurement(), 3) for d in msp.query("DIMENSION")]


def test_a_one_shot_new_bend_shows_its_own_radius(tmp_path):
    msp = _plan(tmp_path, "shoe", new_bend="shoe", new_bend_radius_in=10).modelspace()
    radii = sorted(round(d.get_measurement(), 3) for d in msp.query("DIMENSION") if d.dimtype == 4)
    assert radii == [10.0, 15.0]


def test_only_a_shoe_numbers_no_shots(tmp_path):
    # 2 in EMT inside 4 in PVC R 16: R 11.652 is under the 12 in segment minimum, so only a one-shot shoe makes it
    # and the answer gives no shot marks. The drawing numbers none either.
    msp = _plan(tmp_path, "shoe-only", existing_trade_size="4", existing_conduit_type="PVC schedule 40",
                existing_centerline_radius_in=16, new_trade_size="2").modelspace()
    texts = [e.dxf.text for e in msp.query("TEXT[layer=='MARKS']")]
    assert not [t for t in texts if t.isdigit()]
