"""Write the matching-bend plan as a DXF for CAD, with real dimensions on named layers, in inches.

Optional: needs the ``drawings`` extra (ezdxf). The engine does every number; this module only draws the layout the
engine already worked out, so the DXF and the worksheet cannot disagree. Run it as
``python -m ohmni_fieldcraft.documents.matching_bend_dxf --input input.json --output plan.dxf``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from itertools import pairwise
from pathlib import Path

import ohmni_calc
from ohmni_calc.core import inches

TITLE = "Ohmni Fieldcraft \u2014 matching bends"
LAYERS = {  # name: (ACI color, linetype)
    "EXISTING": (8, "Continuous"),
    "EXISTING-CL": (8, "CENTER"),
    "NEW": (5, "Continuous"),
    "NEW-CL": (5, "CENTER"),
    "MARKS": (7, "Continuous"),
    "DIMS": (3, "Continuous"),
    "TITLE": (7, "Continuous"),
}
TEXT_H = 0.35


def _ezdxf():
    try:
        import ezdxf
    except ImportError as exc:  # the base install does not carry it
        raise RuntimeError("The DXF drawing needs the optional drawings add-on (ezdxf). Install it with "
                           "'uv sync --extra drawings' or 'pip install \"ohmni-fieldcraft[drawings]\"'.") from exc
    return ezdxf


def _wall(pieces, offset: float):
    """One wall (or the centerline at offset 0) of a traced pipe: lines and arcs, mitered at the shot corners."""
    prims = []
    for p in pieces:
        if p[0] == "line":
            _, _, ln, x, y, h = p
            nx, ny = -math.sin(h), math.cos(h)
            a = (x + offset * nx, y + offset * ny)
            prims.append(["line", a, (a[0] + ln * math.cos(h), a[1] + ln * math.sin(h)), h])
        else:
            _, _, ln, cx, cy, h0, sg, rad = p
            th0 = h0 - sg * math.pi / 2
            prims.append(["arc", (cx, cy), rad - sg * offset, th0, th0 + sg * ln / rad])
    for a, b in pairwise(prims):
        if a[0] == b[0] == "line" and abs(math.sin(b[3] - a[3])) > 1e-9:
            # where the two offset lines cross
            (x1, y1), h1, (x2, y2), h2 = a[1], a[3], b[1], b[3]
            t = ((x2 - x1) * math.sin(h2) - (y2 - y1) * math.cos(h2)) / math.sin(h2 - h1)
            corner = (x1 + t * math.cos(h1), y1 + t * math.sin(h1))
            a[2], b[1] = corner, corner
    return prims


def _draw(msp, prims, layer: str):
    for p in prims:
        if p[0] == "line":
            msp.add_line(p[1], p[2], dxfattribs={"layer": layer})
        else:
            _, center, radius, t0, t1 = p
            lo, hi = (t0, t1) if t1 >= t0 else (t1, t0)
            msp.add_arc(center, radius, math.degrees(lo), math.degrees(hi), dxfattribs={"layer": layer})


def _corners(pieces):
    """The shot corners of a segment bend: where one straight meets the next at an angle."""
    out = []
    for a, b in pairwise(pieces):
        if a[0] == b[0] == "line" and abs(b[5] - a[5]) > 1e-9:
            _, _, ln, x, y, h = a
            out.append(((x + ln * math.cos(h), y + ln * math.sin(h)), (a[5] + b[5]) / 2))
    return out


def _radius_angles(angle: float) -> tuple[float, float]:
    """Where the two radius dimensions meet their arcs, in DXF degrees: a quarter of the bend either side of its
    middle. The bend starts straight below the center (-90) and turns counterclockwise through the angle."""
    mid = -90.0 + angle / 2
    return mid + angle / 4, mid - angle / 4


def _between_shots(target: float, angle: float, shots) -> float:
    """Move a radius dimension off the shot marks of a segment bend: to the nearest place between two marks, where
    that straight touches the bend's circle, and not between marks 1 and 2 (with two shots, the end of the bend).
    Smooth bends keep the target."""
    if not shots or shots < 2:
        return target
    per = angle / shots
    if shots < 3:                        # between shots 1 and 2 is the spacing dimension's place: the end of the bend
        return -90.0 + angle
    k = min(max(math.floor((target + 90.0) / per + 0.5), 2), shots - 1)
    return -90.0 + per * k


def _inch_setup(doc) -> None:
    """Make every place a CAD program reads units or scale say inches, one to one."""
    doc.header["$INSUNITS"] = 1        # inches
    doc.header["$MEASUREMENT"] = 0     # imperial
    doc.header["$DIMLFAC"] = 1.0
    # One TrueType face for every word, so the dash in the title and the dimension numbers draw in any program.
    doc.styles.get("Standard").dxf.font = "arial.ttf"
    for ds in list(doc.dimstyles):
        if ds.dxf.name.startswith("EZ_M_"):      # the stock metric styles: meters shown in centimeters
            doc.dimstyles.remove(ds.dxf.name)
            continue
        # The stock EZDXF styles scale every measurement by 100. A dimension drawn later in CAD would read 100 times
        # long, so the styles themselves say 1, not only the dimensions written here.
        ds.dxf.dimlfac = 1.0
        ds.dxf.dimtxsty = "Standard"


def _zoom_to_drawing(doc, msp) -> None:
    """Record the drawing's extents and open the view on it, not on a speck at the origin."""
    from ezdxf import bbox, zoom
    ext = bbox.extents(msp)
    if ext.has_data:
        msp.reset_extents(ext.extmin, ext.extmax)     # written to the header's $EXTMIN and $EXTMAX on save
        zoom.extents(msp, factor=1.05)


def _from_pipe_end(pieces, y: float):
    """The new pipe drawn from its own end, x = 0, where the tape is hooked: lengthened or cut back to start there."""
    first = pieces[0]
    if first[0] != "line" or abs(first[5]) > 1e-9:
        return list(pieces)
    x = first[3]
    if x > 1e-9:
        return [("line", 0.0, x, 0.0, y, 0.0)] + list(pieces)
    if x < -1e-9 and first[2] + x > 1e-9:
        return [("line", first[1], first[2] + x, 0.0, y, 0.0)] + list(pieces[1:])
    return list(pieces)


def _pipe(msp, pieces, od: float, layer: str):
    for off in (od / 2, -od / 2):
        _draw(msp, _wall(pieces, off), layer)
    _draw(msp, _wall(pieces, 0.0), layer + "-CL")


def export_matching_bend_dxf(inputs: dict, path: str | Path) -> Path:
    """Run matching-bend on these inputs and write its plan to ``path`` as a DXF. Returns the path."""
    ezdxf = _ezdxf()
    from ezdxf.enums import TextEntityAlignment

    result = ohmni_calc.run("matching-bend", inputs)
    lay = result._layout
    doc = ezdxf.new("R2010", setup=True)
    _inch_setup(doc)
    for name, (color, ltype) in LAYERS.items():
        doc.layers.add(name, color=color, linetype=ltype)
    msp = doc.modelspace()
    dim = {"dimtxt": TEXT_H, "dimasz": 0.25, "dimdec": 3, "dimexo": 0.1, "dimexe": 0.15, "dimlfac": 1.0}

    def text(s: str, at, height: float = TEXT_H, layer: str = "TITLE", align=TextEntityAlignment.LEFT):
        msp.add_text(s, height=height, dxfattribs={"layer": layer}).set_placement(at, align=align)

    od_e, od_n, x0, y_n = lay["od_e"], lay["od_n"], lay["x0"], lay["y_n"]
    _pipe(msp, lay["existing"], od_e, "EXISTING")
    new = lay.get("new")
    if new:
        if lay["ref"]:
            new = _from_pipe_end(new, y_n)
        _pipe(msp, new, od_n, "NEW")

    # The start line, squared across both pipes: well past the existing pipe, just past the new one, whose marks
    # are named on that side. Its name beside the existing pipe's end of it, before the line: the new pipe's side
    # carries the dimension from the pipe's end, and past the line the bend and its radius dimensions run.
    sign = 1.0 if y_n > 0 else -1.0
    end_e, end_n = -sign * (od_e / 2 + 0.75), y_n + sign * (od_n / 2 + 0.25)
    msp.add_line((x0, end_e), (x0, end_n), dxfattribs={"layer": "MARKS"})
    text("existing start" if lay["offset"] else "start of bend", (x0 - 0.25, end_e), layer="MARKS",
         align=TextEntityAlignment.MIDDLE_RIGHT)

    # Marks are square across the new pipe. Their numbers and the dimension between two of them go on the side away
    # from the existing pipe, so nothing sits on a pipe: the dimension between marks 1 and 2 next to the pipe, and
    # those two numbers beyond it.
    away = 1.0 if lay["side"] == "inside" else -1.0      # in the new pipe's left normal
    half = od_n / 2 + 0.25
    lift = 0.0 if away > 0 else 0.45     # a dimension's number reads above its line: on this side, toward the pipe
    if new and lay.get("how") == "segment":
        corners = _corners(new)
        for i, ((cx, cy), h) in enumerate(corners, start=1):
            nx, ny = -math.sin(h), math.cos(h)
            msp.add_line((cx - nx * half, cy - ny * half), (cx + nx * half, cy + ny * half),
                         dxfattribs={"layer": "MARKS"})
            out = od_n / 2 + (1.7 if i <= 2 and len(corners) > 1 else 0.7)
            lab = (cx + away * nx * out, cy + away * ny * out)
            text(str(i), lab, layer="MARKS", align=TextEntityAlignment.MIDDLE_CENTER)
        if len(corners) > 1:
            (p1, _), (p2, _) = corners[0], corners[1]
            msp.add_aligned_dim(p1, p2, distance=away * (od_n / 2 + 0.55 + lift), dimstyle="EZDXF", override=dim,
                                dxfattribs={"layer": "DIMS"}).render()
    elif new and lay.get("offset"):
        th = math.radians(lay["angle"])
        m1, m2 = lay["marks"]
        nx, ny = -math.sin(th / 2), math.cos(th / 2)    # square to the pipe at the middle of each bend
        # The dimension between the marks runs beside the pipe's middle run, on the inside of one of the two bends.
        # There the pipe cuts in from the corner, so set it out far enough to clear that bend's inner wall.
        r_n = lay["r_n"]
        wall_in = math.sqrt(max(0.0, (r_n - od_n / 2) ** 2 - (r_n * math.tan(th / 2)) ** 2))
        off = max(od_n / 2 + 0.45 + lift, r_n - wall_in + 0.3)
        # The names beyond that dimension, all of each word: a word about 1.3 inches wide, level, leans its near
        # corner toward the dimension's line by half its width x sin(angle).
        out = (off + 0.15 + 0.65 * math.sin(th)) / math.cos(th / 2)
        marks = ((m1, y_n), (m1 + (m2 - m1) * math.cos(th), y_n + (m2 - m1) * math.sin(th)))
        for i, (px, py) in enumerate(marks, 1):
            msp.add_line((px - nx * half, py - ny * half), (px + nx * half, py + ny * half),
                         dxfattribs={"layer": "MARKS"})
            text(f"mark {i}", (px + away * nx * out, py + away * ny * out), layer="MARKS",
                 align=TextEntityAlignment.BOTTOM_CENTER if away > 0 else TextEntityAlignment.TOP_CENTER)
        # the distance between the marks, corner to corner along the run between the bends
        msp.add_aligned_dim(marks[0], marks[1], distance=away * off, dimstyle="EZDXF", override=dim,
                            dxfattribs={"layer": "DIMS"}).render()

    # The gap, between the pipes on the straight before the bend. The centerline spacing just past the existing
    # pipe's end, or past both pipes' ends when its number would not fit beside the new pipe: no wall through it.
    xg = x0 - 0.5 * max(4.0, 0.6 * lay["r_e"], 2 * lay["s"])
    msp.add_linear_dim(base=(xg - 1.5, 0), p1=(xg, sign * od_e / 2), p2=(xg, y_n - sign * od_n / 2), angle=90,
                       dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()
    x_end = lay["existing"][0][3]
    x_new = new[0][3] if new else x_end
    half_words = 0.12 * len(f"{abs(y_n):.3f}".rstrip("0").rstrip(".")) + 0.1
    if x_new < x_end and half_words > abs(y_n) / 2 - od_n / 2 - 0.15:
        x_end_n = x_new
    else:
        x_end_n = x_end
    msp.add_linear_dim(base=(min(x_end, x_end_n) - 1.0, 0), p1=(x_end, 0.0), p2=(x_end_n, y_n), angle=90,
                       dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()

    # the start mark from the end of the new pipe, when they gave where the existing bend starts
    if lay["ref"] and new and lay.get("start") is not None:
        y_dim = y_n + sign * (od_n / 2 + 2.0)
        msp.add_linear_dim(base=(0, y_dim), p1=(0.0, y_n), p2=(lay["start"], y_n), angle=0,
                           dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()

    # Both radii, for a single bend, each line meeting its arc between two shot marks, never on one. The inner pipe's
    # number sits out past the outside of the turn, its line crossing the other pipe where no shot is numbered; the
    # existing radius, when the new pipe runs outside it, sits in the open inside the turn.
    if not lay["offset"]:
        seg_n = lay.get("shots") if new and lay.get("how") == "segment" else None
        outside = bool(new) and lay["side"] == "outside"
        a_old, a_new = _radius_angles(lay["angle"])
        a_new = _between_shots(a_new, lay["angle"], seg_n)
        a_old = _between_shots(a_old, lay["angle"], lay.get("seg_e"))
        if math.isclose(a_old, a_new) and not outside:
            a_old = _radius_angles(lay["angle"])[0]
        c_e = (x0, lay["r_e"])
        far = lay["r_e"] + od_e / 2                       # the farthest thing out, from the existing bend's center
        if outside:
            far = max(far, lay["r_n"] + od_n / 2 + (1.9 if seg_n else 0.0))
        dims = [(c_e, lay["r_e"], a_old, not outside)]
        if new:   # from its own center when it is bent on its own shoe
            dims.append(((lay["start"], y_n + lay["r_n"]), lay["r_n"], a_new, True))
        for (cx, cy), rad, ang, out in dims:
            words = f"R{rad:.3f}".rstrip("0").rstrip(".")
            out_r = far + math.dist((cx, cy), c_e) + 0.4 + 0.12 * len(words) if out else rad / 2
            at = (cx + out_r * math.cos(math.radians(ang)), cy + out_r * math.sin(math.radians(ang)))
            msp.add_radius_dim((cx, cy), radius=rad, angle=ang, location=at, dimstyle="EZ_RADIUS", override=dim,
                               dxfattribs={"layer": "DIMS"}).render()

    # title block, under everything drawn, with every mark's row
    from ezdxf import bbox
    drawn = bbox.extents(msp)
    xs = [p for prim in _wall(lay["existing"], 0.0) for p in (prim[1][0],)]
    left = min(min(xs + [0.0]) - 6.0, drawn.extmin.x - 1.0)
    top = min(min(0.0, y_n) - max(od_e, od_n) - 3.0, drawn.extmin.y - 2.0)
    w, h = 44.0, 7.5 + 0.55 * len(lay.get("rows") or [])
    msp.add_lwpolyline([(left, top), (left + w, top), (left + w, top - h), (left, top - h)], close=True,
                       dxfattribs={"layer": "TITLE"})
    text(TITLE, (left + 0.6, top - 1.0), height=0.6, align=TextEntityAlignment.TOP_LEFT)
    text(lay["headline"], (left + 0.6, top - 2.1), align=TextEntityAlignment.TOP_LEFT)
    text(f"Existing {lay['name_e']}, R {inches(lay['r_e'])}. New {lay['name_n']} on the {lay['side']}, "
         f"{inches(lay['gap'])} gap.", (left + 0.6, top - 2.8), align=TextEntityAlignment.TOP_LEFT)
    text("Plan view. Units: inches. Marks measured along the new pipe "
         + ("from its end." if lay["ref"] else "from the start mark.") + " Not a stamped layout.",
         (left + 0.6, top - 3.5), align=TextEntityAlignment.TOP_LEFT)
    y = top - 4.6
    for lab, off, absol in lay.get("rows") or []:
        text(f"{lab:<8} {inches(off):>9} from start" + (f"   {inches(absol):>9} from end" if lay["ref"] else ""),
             (left + 0.6, y), height=0.3, align=TextEntityAlignment.TOP_LEFT)
        y -= 0.55
    _zoom_to_drawing(doc, msp)
    path = Path(path)
    doc.saveas(path)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write the matching-bend plan as a DXF, in inches.")
    parser.add_argument("--input", required=True, help="The same JSON input the calculator takes.")
    parser.add_argument("--output", required=True, help="Where to write the .dxf file.")
    args = parser.parse_args(argv)
    try:
        inputs = json.loads(Path(args.input).read_text(encoding="utf-8"))
        out = export_matching_bend_dxf(inputs, args.output)
    except (RuntimeError, ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
