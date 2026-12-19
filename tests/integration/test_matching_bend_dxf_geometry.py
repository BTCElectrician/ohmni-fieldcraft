"""The DXF's geometry helpers, checked with the standard library only, so this runs even without ezdxf."""
import math

import ohmni_calc
from ohmni_fieldcraft.documents.matching_bend_dxf import (
    _corners,
    _from_pipe_end,
    _radius_angles,
    _wall,
)


def _example(**changes):
    return ohmni_calc.run("matching-bend", dict(ohmni_calc.REGISTRY["matching-bend"]["example"], **changes))._layout


def test_radius_dimensions_sit_on_the_bend():
    # A 90 starts straight below the center (-90) and ends level with it (0): middle -45, a quarter each side.
    assert _radius_angles(90) == (-22.5, -67.5)
    lay = _example()
    for ang in _radius_angles(lay["angle"]):
        assert -90 < ang < -90 + lay["angle"]
        # the point the dimension touches is on the existing centerline arc
        x = lay["x0"] + lay["r_e"] * math.cos(math.radians(ang))
        y = lay["r_e"] + lay["r_e"] * math.sin(math.radians(ang))
        assert y < lay["r_e"] and x > lay["x0"]
    assert _radius_angles(30) == (-67.5, -82.5)


def test_shot_corners_and_walls_match_the_worksheet():
    lay = _example()
    corners = _corners(lay["new"])
    assert len(corners) == 10
    (p1, _), (p2, _) = corners[0], corners[1]
    assert round(math.dist(p1, p2), 4) == round(lay["d"], 4)           # 1.8094
    # the first corner is half a spacing past the start, on the new pipe's line
    assert math.isclose(p1[0], lay["start"] + lay["d"] / 2, abs_tol=1e-9)
    inner, outer = _wall(lay["new"], lay["od_n"] / 2), _wall(lay["new"], -lay["od_n"] / 2)
    assert math.isclose(math.dist(inner[0][1], outer[0][1]), lay["od_n"], abs_tol=1e-9)


def test_new_pipe_is_drawn_from_its_own_end():
    lay = _example()
    pieces = _from_pipe_end(lay["new"], lay["y_n"])
    assert pieces[0][3] == 0.0 and pieces[1][3] > 0           # lengthened back to x = 0
    lay = _example(to_existing_start_in=3)
    first = lay["new"][0]
    assert first[3] < 0                                        # the plan's lead-in runs behind the pipe's end
    cut = _from_pipe_end(lay["new"], lay["y_n"])
    assert cut[0][3] == 0.0 and math.isclose(cut[0][2], first[2] + first[3])


def test_radius_dimensions_move_off_shot_marks():
    from ohmni_fieldcraft.documents.matching_bend_dxf import _between_shots
    # Smooth bends keep the spot.
    assert _between_shots(-67.5, 90, None) == -67.5
    # Ten 9-degree shots on a 90: marks at -85.5, -76.5, ... The spot -67.5 is mark 3; it moves to where the third
    # straight touches the circle, between marks 3 and 4, never between marks 1 and 2 where the spacing is dimensioned.
    for target in (-67.5, -22.5, -89.0, -1.0):
        got = _between_shots(target, 90, 10)
        marks = [-90 + 9 * (k - 0.5) for k in range(1, 11)]
        assert min(abs(got - m) for m in marks) == 4.5
        assert got >= -90 + 9 * 2
    # Two shots: the end of the bend.
    assert _between_shots(-60, 30, 2) == -60.0
