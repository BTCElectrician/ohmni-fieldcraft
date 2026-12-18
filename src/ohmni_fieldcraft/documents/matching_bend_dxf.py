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
    doc.header["$INSUNITS"] = 1        # inches
    doc.header["$MEASUREMENT"] = 0     # imperial
    for name, (color, ltype) in LAYERS.items():
        doc.layers.add(name, color=color, linetype=ltype)
    msp = doc.modelspace()
    # dimlfac 1: the stock EZDXF styles scale measurements by 100 (meters shown in centimeters)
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

    # the start line, squared across both pipes
    reach = max(od_e, od_n) / 2 + 0.75
    msp.add_line((x0, min(0.0, y_n) - reach), (x0, max(0.0, y_n) + reach), dxfattribs={"layer": "MARKS"})
    text("existing start" if lay["offset"] else "start of bend", (x0, min(0.0, y_n) - reach - 0.5), layer="MARKS",
         align=TextEntityAlignment.TOP_CENTER)

    # shot marks, numbered on the side away from the existing pipe
    if new and lay.get("how") == "segment":
        toward = -1.0 if lay["side"] == "inside" else 1.0     # away from the existing pipe, in the pipe's left normal
        for i, ((cx, cy), h) in enumerate(_corners(new), start=1):
            nx, ny = -math.sin(h), math.cos(h)
            half = od_n / 2 + 0.25
            msp.add_line((cx - nx * half, cy - ny * half), (cx + nx * half, cy + ny * half),
                         dxfattribs={"layer": "MARKS"})
            lab = (cx - toward * nx * (half + 0.45), cy - toward * ny * (half + 0.45))
            text(str(i), lab, layer="MARKS", align=TextEntityAlignment.MIDDLE_CENTER)
        corners = _corners(new)
        if len(corners) > 1:
            (p1, h), (p2, _) = corners[0], corners[1]
            msp.add_aligned_dim(p1, p2, distance=-(od_n + 1.0) * (1 if lay["side"] == "inside" else -1),
                                dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()
    elif new and lay.get("offset"):
        th = math.radians(lay["angle"])
        m1, m2 = lay["marks"]
        nx, ny = -math.sin(th / 2), math.cos(th / 2)    # square to the pipe at the middle of each bend
        half = od_n / 2 + 0.25
        for i, (px, py) in enumerate(((m1, y_n), (m1 + (m2 - m1) * math.cos(th), y_n + (m2 - m1) * math.sin(th))), 1):
            msp.add_line((px - nx * half, py - ny * half), (px + nx * half, py + ny * half),
                         dxfattribs={"layer": "MARKS"})
            text(f"mark {i}", (px + nx * (half + 0.3), py + ny * (half + 0.3)), layer="MARKS",
                 align=TextEntityAlignment.BOTTOM_CENTER)

    # gap and centerline spacing, on the straight before the bend
    xg = x0 - 0.5 * max(4.0, 0.6 * lay["r_e"], 2 * lay["s"])
    sign = 1.0 if y_n > 0 else -1.0
    msp.add_linear_dim(base=(xg - 1.5, 0), p1=(xg, sign * od_e / 2), p2=(xg, y_n - sign * od_n / 2), angle=90,
                       dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()
    msp.add_linear_dim(base=(xg - 3.5, 0), p1=(xg, 0.0), p2=(xg, y_n), angle=90,
                       dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()

    # the start mark from the end of the new pipe, when they gave where the existing bend starts
    if lay["ref"] and new and lay.get("start") is not None:
        y_dim = y_n + sign * (od_n / 2 + 2.0)
        msp.add_linear_dim(base=(0, y_dim), p1=(0.0, y_n), p2=(lay["start"], y_n), angle=0,
                           dimstyle="EZDXF", override=dim, dxfattribs={"layer": "DIMS"}).render()

    # both radii, from the shared center, for a single bend
    if not lay["offset"]:
        center = (x0, lay["r_e"])
        a_old, a_new = _radius_angles(lay["angle"])
        msp.add_radius_dim(center, radius=lay["r_e"], angle=a_old, dimstyle="EZ_RADIUS", override=dim,
                           dxfattribs={"layer": "DIMS"}).render()
        if new and lay.get("how") in ("segment", "heat"):
            msp.add_radius_dim(center, radius=lay["r_n"], angle=a_new, dimstyle="EZ_RADIUS", override=dim,
                               dxfattribs={"layer": "DIMS"}).render()

    # title block, under the drawing
    xs = [p for prim in _wall(lay["existing"], 0.0) for p in (prim[1][0],)]
    left = min(xs + [0.0]) - 6.0
    top = min(0.0, y_n) - max(od_e, od_n) - 3.0
    w, h = 44.0, 7.5 + 0.55 * min(len(lay.get("rows") or []), 14)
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
    for lab, off, absol in (lay.get("rows") or [])[:14]:
        text(f"{lab:<8} {inches(off):>9} from start" + (f"   {inches(absol):>9} from end" if lay["ref"] else ""),
             (left + 0.6, y), height=0.3, align=TextEntityAlignment.TOP_LEFT)
        y -= 0.55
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
