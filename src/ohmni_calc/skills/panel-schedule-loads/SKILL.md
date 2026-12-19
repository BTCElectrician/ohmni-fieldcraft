---
name: ohmni-panel-schedule-loads
description: Turn a printed, phase-assigned panel schedule into the load rows, nonlinear share, conductor count and harmonic allowance that commercial-service-study needs. Use when a drawing prints a panel schedule with VA or kVA on each phase but no engineer's phase-by-phase demand calculation.
---

# Panel schedule to study loads

Use this before `commercial-service-study` when the drawing prints a panel
schedule with the load on each phase. It does the arithmetic. You do the
reading.

## Write the rows down

One row per printed circuit. Split a circuit into two rows when the drawing
shows two kinds of load on it (lighting and fans on one breaker, for
example), and give both rows the same `circuit_number`. Copy from the
schedule as printed:

- `circuit_number`, `load_name`, `poles`, `trip`, `load_classification`
  (the printed letter or word, if any).
- `phase_a`, `phase_b`, `phase_c`: the load printed under each phase. Leave a
  blank cell out. Set `phase_load_unit` to `VA` or `kVA`, whichever the
  schedule prints.
- `source`: sheet, panel and circuit, plus anything you used from another
  sheet (an equipment schedule, a note).

Then mark each loaded row from the drawing. Never from the load name alone.

- `continuous`: true when the drawing or its demand table takes the load at
  125%, or it runs three hours or more (lighting, signs, water heaters, most
  HVAC). Say why in `source`.
- `nonlinear`: true for electronic loads: LED and fluorescent lighting,
  drivers, fans with electronic controls, computers, fire alarm and
  controls. When unsure, mark it true; that is the safe side.
- `demand_category`: `receptacle` for general receptacle load the drawing
  counts with receptacles, otherwise `none`. A receptacle row cannot also be
  continuous; mark a continuous receptacle load `none`.

For a named circuit showing zero, trace the feeder, transfer or demolition
note. Give its `source` and the independent `no_load_basis` if confirmed
empty. Without that evidence, keep the row, report only the populated
totals and hold the demand decision. Never invent a zero for a blank cell.

Spares and spaces with no load need no marks. If you keep a sourced `SPACE`
that prints a zero phase load and has blank or dashed breaker cells, give it
`empty_position: true`, `poles: null` and the printed zero. Use `poles_printed`
and `trip_printed` to preserve a dash. The answer records it in
`empty_panel_positions` and it contributes no connected load or study load row.

Also give `line_to_line_voltage_v`, `line_to_neutral_voltage_v`,
`system_basis` ("ABC four-wire wye"; say in `source` or the study if the
phase sequence is assumed), `schedule_source` (the sheet and panel, with a
link), and the same `nec_edition` or `jurisdiction` you will give the study.

## What it does

- Reads each row's connection from the phases that carry load: one phase is
  line to neutral, two are line to line, three are a three-phase load entered
  as three equal line-to-line legs. A row whose poles or phase loads do not
  fit is refused.
- Applies the receptacle demand table to the receptacle rows as a group
  (first 10 kVA at 100%, the rest at 50%) and shares it out in proportion.
- Totals connected and demand load per phase and the nonlinear share three
  ways: of connected load, of demand load, and of line-to-neutral load. The
  neutral counts as a current-carrying conductor when nonlinear load is more
  than half by any of them; otherwise the count is 3. The reason is written
  out.
- Writes a harmonic allowance labeled assumed: 50% of each phase's nonlinear
  current. Line-to-neutral allowances add in the neutral regardless
  of conductor count. A count of 3 with a nonzero allowance keeps the
  exclusion and dependent service checks open.
- Writes the 220.61(A) neutral minimum from the largest phase's
  line-to-neutral demand.

## Use the answer

`commercial_service_study_input` in the answer is ready to merge into the
`commercial-service-study` input. It carries `load_basis` ("Fieldcraft
reconstruction from <sheet>, not the engineer's phase calculation"),
`load_basis_established` (false for unresolved zero rows), the `loads`, the harmonic fields, the
conductor count, neutral minimum and an exclusion basis only when a count
of 3 has a zero neutral allowance. Never carry a prior exclusion basis
into a new study. Keep reconstructed load rows separate from field evidence.

Save both runs in the job folder. The
[Bullhead City example](../../../../examples/calculations/bullhead-city-service/README.md)
shows the whole path on a real drawing.

## Run this check

From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

```bash
uv run fieldcraft tools panel-schedule-loads
uv run fieldcraft calculate panel-schedule-loads --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
```
