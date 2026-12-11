"""Optional self-contained browser viewer for the already calculated rolling offset."""

import math
from html import escape

from ohmni_fieldcraft.documents.visual import compact


def rolling_viewer(values: dict[str, str | bool | None]) -> str:
    # Projection changes the camera only. All electrical/geometry quantities are
    # the checked Python result and are never recalculated in the browser.
    rise, lateral = float(values['rise_in']), float(values['lateral_in'])
    travel, offset = float(values['centerline_travel_in']), float(values['true_offset_in'])
    run = math.sqrt(max(0.0, travel * travel - offset * offset))
    points = [(-run / 2 - 3, 0, 0), (-run / 2, 0, 0),
              (run / 2, lateral, rise), (run / 2 + 3, lateral, rise)]
    frames = []
    for index in range(8):
        yaw = index * math.pi / 4
        projected = []
        for x, y, z in points:
            a = x * math.cos(yaw) - y * math.sin(yaw)
            b = .38 * (x * math.sin(yaw) + y * math.cos(yaw)) - z
            projected.append((a, b))
        left = min(x for x, _ in projected); right = max(x for x, _ in projected)
        top = min(y for _, y in projected); bottom = max(y for _, y in projected)
        scale = min(500 / max(right - left, .001), 260 / max(bottom - top, .001))
        coords = ' '.join(f'{(x - left) * scale + 50:.1f},{(y - top) * scale + 130:.1f}' for x, y in projected)
        frames.append(f'<polyline points="{coords}" fill="none" stroke="#0875d1" stroke-width="12" stroke-linejoin="round" stroke-linecap="round"/>')
    frame_markup = ''.join(f'<g id="view-{i}" style="display:{"inline" if i == 0 else "none"}">{frame}</g>' for i, frame in enumerate(frames))
    summary = escape(f'Rise {compact(values["rise_in"])} in · lateral {compact(values["lateral_in"])} in · '
                     f'true offset {compact(values["true_offset_in"])} in · '
                     f'centerline travel {compact(values["centerline_travel_in"])} in · '
                     f'ideal bend angle {values["bend_angle_deg"]}°')
    return ("<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Fieldcraft rolling offset viewer</title>"
            "<style>*{box-sizing:border-box}body{font:17px/1.5 system-ui,sans-serif;color:#10283d;background:#f2f7fb;margin:0;padding:24px}"
            "main{max-width:850px;margin:auto;background:white;border:1px solid #c5d4df;border-radius:16px;overflow:hidden}"
            "header{padding:28px 32px 24px;border-top:12px solid #10283d;border-bottom:1px solid #c5d4df}"
            "header small{color:#0875d1;font-weight:750;letter-spacing:.08em}h1{font-size:clamp(1.6rem,4vw,2.3rem);line-height:1.2;margin:12px 0}"
            "header p{margin:0;color:#536979}.stage{padding:24px 32px}.toolbar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:18px}"
            "button{font:inherit;font-weight:700;background:#0875d1;color:white;border:0;border-radius:8px;padding:12px 18px;min-height:48px;cursor:pointer}"
            "button:hover{background:#075ca5}button:focus-visible{outline:3px solid #10283d;outline-offset:3px}"
            "output{margin-left:auto;color:#536979;font-weight:700;white-space:nowrap}"
            "svg{display:block;width:100%;height:auto;border:1px solid #c5d4df;border-radius:12px;background:#f7fafc}"
            ".note{padding:0 32px 28px;color:#536979;font-size:14px;margin:0}@media(max-width:560px){body{padding:12px}header,.stage{padding:20px}"
            "button{flex:1}output{width:100%;margin:0;text-align:center}.note{padding:0 20px 24px}}</style>"
            "<main><header><small>OHMNI / FIELDCRAFT</small><h1>Rolling offset · rotate the view</h1><p>" + summary + "</p></header>"
            "<div class=\"stage\"><div class=\"toolbar\"><button id=\"left\" type=\"button\">Rotate left</button>"
            "<button id=\"right\" type=\"button\">Rotate right</button>"
            "<output id=\"angle\" aria-live=\"polite\">View 1 of 8</output></div>"
            "<svg viewBox=\"0 0 600 450\" role=\"img\" aria-label=\"Rotatable schematic of a rolling offset\">"
            + frame_markup + "</svg></div>"
            "<p class=\"note\">Eight fixed camera views of one checked Python result. Schematic geometry; no bend marks, radius, springback or clearance check. Technical review pending.</p></main>"
            "<script>let view=0;function show(delta){document.getElementById('view-'+view).style.display='none';view=(view+delta+8)%8;document.getElementById('view-'+view).style.display='inline';document.getElementById('angle').textContent='View '+(view+1)+' of 8'}document.getElementById('left').onclick=()=>show(-1);document.getElementById('right').onclick=()=>show(1);</script></html>")
