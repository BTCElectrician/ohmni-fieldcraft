"""Print-friendly SVG lessons from checked result values."""

import json
from decimal import Decimal
from html import escape
from math import cos, pi, sin, sqrt

from ohmni_fieldcraft.contracts.visual import VisualEvidence
from ohmni_fieldcraft.documents.electrical import literal, source_reference

NAVY = "#172d3b"
BLUE = "#12608a"
STEEL = "#52636c"
PALE = "#e9edf0"
LINE = "#b9c5c9"
RED = "#a83d35"
PAPER = "#f8f7f3"


def t(value: object) -> str:
    return escape(str(value), quote=True)


def compact(value: object) -> str:
    raw = str(value)
    return raw.rstrip('0').rstrip('.') if '.' in raw else raw


def text(x: int, y: int, value: object, size: int = 19, color: str = NAVY,
         weight: int = 400) -> str:
    return (f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
            f'font-size="{size}" fill="{color}" font-weight="{weight}">{t(value)}</text>')


def display(x: int, y: int, value: object, size: int = 42, color: str = NAVY) -> str:
    return (f'<text x="{x}" y="{y}" font-family="Georgia, Times New Roman, serif" '
            f'font-size="{size}" fill="{color}">{t(value)}</text>')


def rule(x1: int, y: int, x2: int, color: str = LINE, width: int = 1) -> str:
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="{width}"/>'


def short(value: object, limit: int) -> str:
    value = str(value)
    return value if len(value) <= limit else value[:limit - 1].rstrip() + '…'


def page_frame(title: str, subtitle: str, body: str, footer: str) -> str:
    """Editorial technical-sheet frame; all geometry remains in the caller."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="1188" '
            f'viewBox="0 0 840 1188" style="max-width:100%;height:auto" role="img" aria-label="{t(title)}">'
            f'<rect width="840" height="1188" fill="{PAPER}"/>'
            f'<rect x="44" y="34" width="3" height="1120" fill="{BLUE}"/>'
            f'{text(58, 55, "OHMNI  /  FIELDCRAFT", 16, NAVY, 700)}'
            f'<text x="782" y="55" text-anchor="end" font-family="Courier New, monospace" '
            f'font-size="13" fill="{STEEL}">ELECTRICAL FIELD NOTES</text>'
            f'{rule(58, 75, 782, NAVY, 2)}'
            f'{display(58, 137, title, 42)}'
            f'{text(59, 174, subtitle, 18, STEEL)}'
            f'{rule(58, 198, 782)}'
            f'{body}'
            f'{rule(58, 1129, 782, NAVY, 2)}'
            f'{text(58, 1156, footer, 13, STEEL, 700)}'
            '</svg>')


def shell(title: str, subtitle: str, drawing: str, rows: list[str], footer: str) -> str:
    notes = "".join(text(83, 783 + i * 43, short(line, 76), 17) for i, line in enumerate(rows[:7]))
    body = (drawing + rule(58, 710, 782, NAVY, 2)
            + text(58, 750, "FIELD NOTES", 15, BLUE, 700) + notes)
    return page_frame(title, subtitle, body, footer)


def conduit_svg(label: str, inner_diameter: str, groups: list[tuple[str, int, str]],
                values: dict[str, str | bool | None]) -> str:
    # The sector depicts the checked total area ratio, never a cable packing layout.
    fill = float(values['fill_percent'])
    share = min(fill, 100) / 100
    angle = 2 * pi * share
    cx, cy, radius = 216, 412, 130
    if share >= 1:
        sector = f'<circle id="area-sector" cx="{cx}" cy="{cy}" r="{radius}" fill="{RED if fill > 100 else BLUE}"/>'
    elif share > 0:
        end_x = cx + radius * sin(angle)
        end_y = cy - radius * cos(angle)
        large = int(share > .5)
        sector = (f'<path id="area-sector" d="M{cx} {cy} L{cx} {cy-radius} A{radius} {radius} 0 {large} 1 '
                  f'{end_x:.2f} {end_y:.2f} Z" fill="{BLUE}"/>')
    else:
        sector = ''
    condition = 'CABLE AREA EXCEEDS RACEWAY' if fill > 100 else 'AREA COMPARISON ONLY'
    alert = fill > 100 or not values['individual_fits_inner_diameter']
    percent_label = f'{fill:.3g}%' if fill < .05 else f'{fill:.1f}%' if fill < 10000 else f'{fill:.2e}%'
    bar_width = 322 * share
    drawing = (text(58, 244, '01  /  AREA COMPARISON', 15, BLUE, 700)
               + f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="white" stroke="{LINE}" stroke-width="1.5"/>'
               + sector
               + f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{RED if alert else NAVY}" stroke-width="2"/>'
               + f'<line x1="{cx-radius-22}" y1="{cy+radius+25}" x2="{cx+radius+22}" y2="{cy+radius+25}" stroke="{STEEL}"/>'
               + f'<line x1="{cx-radius}" y1="{cy+radius+18}" x2="{cx-radius}" y2="{cy+radius+32}" stroke="{STEEL}"/>'
               + f'<line x1="{cx+radius}" y1="{cy+radius+18}" x2="{cx+radius}" y2="{cy+radius+32}" stroke="{STEEL}"/>'
               + text(111, 601, 'RACEWAY INSIDE DIAMETER', 14, STEEL, 700)
               + text(111, 633, compact(inner_diameter) + ' in', 24, NAVY, 700)
               + text(459, 298, 'AREA OCCUPIED', 15, BLUE, 700)
               + display(455, 390, percent_label, 68, RED if alert else NAVY)
               + f'<rect x="458" y="424" width="322" height="12" fill="{PALE}"/>'
               + f'<rect id="area-bar" x="458" y="424" width="{bar_width:.1f}" height="12" fill="{RED if alert else BLUE}"/>'
               + text(458, 469, '0', 13, STEEL)
               + text(744, 469, '100%', 13, STEEL)
               + text(458, 522, 'Cable area', 16, STEEL)
               + text(611, 522, compact(values['occupied_area_in2']) + ' in²', 18, NAVY, 700)
               + text(458, 552, 'Raceway area', 16, STEEL)
               + text(611, 552, compact(values['raceway_area_in2']) + ' in²', 18, NAVY, 700)
               + text(458, 608, condition, 15, RED if alert else STEEL, 700)
               + (text(458, 641, 'CABLE OD EXCEEDS RACEWAY ID', 15, RED, 700)
                  if not values['individual_fits_inner_diameter'] else '')
               + text(58, 680, 'RACEWAY  /  ' + short(label, 55), 17, NAVY))
    rows = [f'{count} × {short(name, 43)} — {diameter} in OD' for name, count, diameter in groups]
    if len(groups) == 1:
        _, count, diameter = groups[0]
        rows.append(f'{count} × ({diameter} ÷ {compact(inner_diameter)})² × 100 = {fill:.1f}%')
    else:
        rows.append(f'All cable areas ÷ raceway inside area × 100 = {fill:.1f}%.')
    if values["allowed_fill_percent"] is not None:
        rows.append(f'Compared with the stated {values["allowed_fill_percent"]}% fill limit: {"below" if values["within_supplied_limit"] else "above"}.')
    else:
        rows.append("No fill limit has been checked for this raceway and wiring method.")
    if not values["individual_fits_inner_diameter"]:
        rows.append("A cable outside diameter is larger than the raceway inside diameter.")
    rows.append("Area alone does not show whether the pull will work.")
    return shell("Raceway area", "Cable area compared with the raceway inside area", drawing, rows,
                 "STUDY SHEET  ·  CONFIRM DIMENSIONS AND APPLICABLE FILL RULE")


def rolling_svg(values: dict[str, str | bool | None]) -> str:
    rise, lateral = float(values['rise_in']), float(values['lateral_in'])
    offset, travel = float(values['true_offset_in']), float(values['centerline_travel_in'])
    run = sqrt(max(0.0, travel * travel - offset * offset))
    span = 0 if offset == 0 else 155 + 125 * run / (run + offset)
    maximum = max(rise, lateral, 1e-9)
    plan_shift = 54 * lateral / maximum
    elevation_shift = 54 * rise / maximum
    iso_shift = 0 if offset == 0 else 63 * (rise + .38 * lateral) / (rise + lateral)

    def route(name: str, y: float, shift: float, color: str, width: int) -> str:
        first, second = 255, 255 + span
        return (f'<path id="route-{name}" d="M110 {y:.1f} H{first} L{second:.1f} {y-shift:.1f} H705" '
                f'fill="none" stroke="{color}" stroke-width="{width}" '
                'stroke-linecap="round" stroke-linejoin="round"/>')

    drawing = (text(58, 238, '01  /  THREE VIEWS OF THE SAME RUN', 15, BLUE, 700)
               + rule(58, 376, 782)
               + rule(58, 512, 782)
               + rule(58, 648, 782)
               + text(78, 272, 'ISOMETRIC  /  DIRECTION', 15, BLUE, 700)
               + route('isometric', 330, iso_shift, BLUE, 8)
               + text(78, 426, 'PLAN  /  LATERAL ' + compact(values['lateral_in']) + ' in', 15, BLUE, 700)
               + route('plan', 484, plan_shift, NAVY, 5)
               + text(78, 562, 'ELEVATION  /  RISE ' + compact(values['rise_in']) + ' in', 15, BLUE, 700)
               + route('elevation', 620, elevation_shift, STEEL, 5))
    drawing += (text(224, 358, 'bend 1', 13, STEEL)
                + text(520, 358, 'bend 2', 13, STEEL))
    rows = [f'√({compact(values["rise_in"])}² + {compact(values["lateral_in"])}²) = {compact(values["true_offset_in"])} in true offset',
            f'{compact(values["true_offset_in"])} ÷ sin({values["bend_angle_deg"]}°) = {compact(values["centerline_travel_in"])} in centerline travel',
            "Travel is the ideal diagonal between bends, not a field mark.",
            "Route: straight → bend 1 → diagonal → bend 2 → parallel finish.",
            "Sketch shows direction only; do not measure it for bend marks.",
            "Check bender radius, take-up, springback, and field obstructions."]
    return shell("Rolling offset", "Plan, elevation, and isometric views", drawing, rows,
                 "STUDY SHEET  ·  NO CUT LENGTH OR BEND MARKS SHOWN")


def sheet(title: str, values: dict, evidence: VisualEvidence,
          resolved_groups: list[tuple[str, int, str]] | None = None) -> str:
    """Show the checked result as a worked lesson without calculating it again."""
    supplied = evidence.input_snapshot
    lines = [f"# {title}", "", "**Work the example, then ask your agent to change the numbers.**", ""]
    if evidence.method_id == "V01.conduit-area":
        groups = resolved_groups or []
        raceway_id = supplied["raceway_inner_diameter_in"]
        percent_shown = f'{Decimal(values["fill_percent"]):.2f}'
        lines += [f"**{percent_shown}% occupied area.** Check the applicable limit separately.", "",
                  "## What are we finding?", "",
                  "The percentage of the raceway's inside cross-sectional area occupied by the stated round cables. This is an area calculation, not a permitted fill percentage or a pulling plan.",
                  "", "## Numbers to use", "",
                  f'- Raceway inside diameter: **{literal(raceway_id)} in** ({literal(supplied["raceway_label"])}).']
        lines += [f'- {count} × {literal(name)}, outside diameter **{literal(diameter)} in** each.'
                  for name, count, diameter in groups]
        lines += ["", "## Work the math", "",
                  ("1. A round cross-section has area **π × diameter² ÷ 4**. Add the area of every cable."
                   f' The checked cable total is **{compact(values["occupied_area_in2"])} in²**.'),
                  f'2. For the raceway, **π × {literal(raceway_id)}² ÷ 4 = {compact(values["raceway_area_in2"])} in²**.',
                  f'3. Using the unrounded areas, **cable area ÷ raceway area × 100 ≈ {percent_shown}%** of the inside area. The areas printed above are rounded, so dividing their last displayed digits may differ slightly.']
        if len(groups) == 1:
            _, count, diameter = groups[0]
            lines += ["", (f'Check it another way: **{count} × ({literal(diameter)} ÷ '
                           f'{literal(raceway_id)})² × 100 ≈ {percent_shown}%**. '
                           'The π and ÷ 4 cancel in the ratio.')]
        lines += ["", "## What does that answer mean?", "",
                  "It describes occupied *area*, not how the cables lie in the raceway or whether they can be pulled."]
        if values["allowed_fill_percent"] is None:
            lines += ["No applicable fill limit was established for this practice raceway and wiring method. Do not call the result code-compliant."]
        else:
            comparison = "at or below" if values["within_supplied_limit"] else "above"
            lines += [f'The calculated area is {comparison} the **supplied** {compact(values["allowed_fill_percent"])}% limit. The supplied rule still needs its job-specific applicability checked.']
        lines += ["", "## Try the next one", "",
                  "Keep the exact cable and raceway; change only the cable count. Predict whether the occupied percentage rises in the same proportion. Ask your agent to run it and show the new steps."]
    else:
        rise = supplied["rise_in"]
        lateral = supplied["lateral_in"]
        angle = supplied["bend_angle_deg"]
        offset = compact(values["true_offset_in"])
        travel = compact(values["centerline_travel_in"])
        lines += [f"**{offset} in true offset · {travel} in ideal travel.** This is geometry only.", "",
                  "## What are we finding?", "",
                  "First combine the perpendicular rise and sideways offset into one true offset. Then find the ideal sloped centerline distance between two equal-angle bends.",
                  "", "## Numbers to use", "",
                  f'- Rise: **{literal(rise)} in**; sideways offset: **{literal(lateral)} in**. These are perpendicular centerline changes.',
                  f'- Bend angle used for the ideal geometry: **{angle}°**.',
                  "", "## Work the math", "",
                  f'1. True offset: **√({literal(rise)}² + {literal(lateral)}²) = {offset} in**. This is the diagonal across the rise and sideways offset, not either one alone.',
                  f'2. Centerline travel: **{offset} ÷ sin({angle}°) = {travel} in** along the ideal diagonal between bends.',
                  "", "## What does that answer mean?", "",
                  "The three views show direction only; they are not to scale. Travel is not a conduit cut length, a first mark, or the spacing for a particular bender. Check radius, take-up, springback, straight length, and obstructions before laying out a field bend.",
                  "", "## Try the next one", "",
                  "Keep the rise and sideways offset, change only the bend angle to another supported angle, and predict whether travel gets longer or shorter. Ask your agent to run it and explain why."]
    lines += ["", "## Ask for ten practice problems", "",
              '> “Give me 10 new fictional problems like this. Ask me one at a time, give me a hint if I ask, and check each answer with Fieldcraft before you show the worked math.”',
              "", "## Where the numbers came from", ""]
    lines += [f'- {source_reference(value)}' for value in evidence.source_refs]
    lines += ["", "## Complete calculation record", "",
              "The worked steps above may round values. The fields below preserve the supplied inputs and returned values; null means not supplied or not determined.",
              f"- Method: {literal(evidence.method_id)}; version: {literal(evidence.method_version)}.",
              f"- {literal(evidence.precision)}",
              f"- Input SHA-256: {literal(evidence.input_sha256)}.",
              "- Engineering use is not approved; qualified technical review is pending.",
              "", "### Inputs", ""]
    lines += [f'- {literal(key)}: {literal(json.dumps(value, ensure_ascii=True))}'
              for key, value in supplied.items()]
    lines += ["", "### Returned values", ""]
    lines += [f'- {literal(key)}: {literal(json.dumps(value, ensure_ascii=True))}'
              for key, value in values.items()]
    lines += ["", "### Reference versions", ""]
    lines += ([f'- {literal(key)}: {literal(value)}' for key, value in evidence.reference_versions.items()]
              or ["- No catalog reference version used."])
    lines += ["", "### Limits", ""]
    lines += [f'- {literal(value)}' for value in evidence.limitations]
    return "\n".join(lines + [""])
