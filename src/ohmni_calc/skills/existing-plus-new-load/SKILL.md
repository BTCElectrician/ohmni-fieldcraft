---
name: ohmni-existing-plus-new-load
description: Check whether an existing service or feeder can take a new load when somebody already found the existing demand (a 220.87 load schedule printed on a switchboard sheet, a utility's demand letter, an engineer's study), by running the Ohmni existing-plus-new-load calculator and showing the worksheet and a bar against the rating. Use when a drawing prints a load study with a peak demand row, when a switchboard schedule prints totals only and the sheet carries its own 220.87 study, or when they have a demand figure but not the meter data. When they have the raw readings, use load-study instead.
---

# Existing plus new load

## What it answers

One question: with the new load on, is the board still under its rating. The
method is the one the code gives for existing loads (220.87 and its
Exception; its 1.25, 15 minute, 30 day and one year figures were checked
against the printed NFPA 70-2017 on 2026-11-20 and the printed NFPA 70-2023 on
2026-12-10, which keeps them at 220.87; 2020 is believed to keep it too, check
your book): the existing peak, times 1.25, plus the new load, against the rating of
the service or the ampacity of the feeder.

It answers twice. **As the study counts it**: the figure the source gives, at
its own power factor, plus each new load at its demand (times 1.25 when it runs
three hours or more, this pack's reading of the feeder and service rules), less
the loads coming out. That is the number you check the printed study against.
**At the heavy end**: an assumed power factor worked at 0.80, a figure not from
the highest loaded phase raised 10 percent (25 on 120/240 and 220 to 250 V
three-phase), a year of half-hour or hourly demand raised 10 or 15 percent, a
single-phase new load counted on its one phase, and no credit for a load coming
out. These are comparison assumptions. An assumed power factor, an unknown
phase split or a coarse recording can still leave the actual peak uncertain.

When the supplied study total fits and the higher scenario goes over, the
worksheet marks the result MARGINAL and identifies the evidence needed. It also
checks the rule's conditions one at a time: a year of data, or 30 days or more;
on the 30 day way, the highest-loaded phase, the building in use, the larger of the heating or cooling
load in the figure, and no solar or peak shaving (the 30 day way is not allowed
with them). A condition nobody stated is MARGINAL, not a pass.

## Work it out with them

1. Find the existing figure and its source. On a drawing it is usually a load
   schedule beside the switchboard schedule: a PEAK DEMAND row, a 25 percent
   row citing 220.87, ADDED LOAD rows, REMOVED LOAD rows, and notes saying how
   the data was recorded and what power factor was used. Read the notes. They
   carry half the inputs.
2. Ask only what the source does not say, one or two things at a time:
   - `existing_basis`: `year`, `30 day`, or `unknown`. A note like "30-day
     demand power load study" is `30 day`; take `recording_days` off the dates.
   - The figure, one form only, as printed: `existing_peak_kw` or
     `existing_peak_w` (with `existing_power_factor` and
     `existing_power_factor_basis`, `measured` or `assumed`),
     `existing_peak_kva`, `existing_peak_va`, or `existing_peak_amps`.
     "Power factor assumed to be 0.9" is `assumed`.
   - `existing_on_highest_phase`: yes, no, or unknown. A three-phase total
     from a power logger is not the highest phase.
   - For a highest-phase reading on a system with more than one leg, use
     `existing_peak_amps` directly when the source gives it. If the source
     gives W, kW, VA or kVA for that phase alone, set `existing_power_basis`
     to `one_phase` and give the measured phase voltage as `existing_phase_volts`.
     Use `system_equivalent` only when the source already converted the highest
     phase current to equivalent system power. If the basis is unclear, give
     `unknown` and ask for the meter row or highest phase amps. Withhold
     capacity until the source resolves it.
   - On the 30 day way: `building_in_use`, `heating_cooling_included`, yes, no,
     or unknown. If something big was off, `load_not_running_kva`.
   - `onsite_generation_or_peak_shaving`: yes, no, or unknown. A standby
     generator on a transfer switch is not peak shaving; ask whether it ever
     runs in parallel.
   - On a year of data: `demand_interval_minutes`, 15, 30, 60, or unknown.
   - `service_or_feeder`, `rating_amps`, and for a feeder
     `conductor_ampacity_amps`. `phase` and `volts` line to line.
   - `new_loads`: one row per added load, with `name`, `source`, one of `kva`,
     `va` or `amps`, `continuous` yes or no, and `phase` (a single-phase load
     also gives its `volts`). When the design counts it lower than its
     connected load (a rack derate in a note), give `demand_kva` or
     `demand_va` and `demand_basis`. A reduction row printed under REMOVED
     LOAD that only derates the new load belongs here, not under removed loads.
   - `removed_loads`: loads coming out that were in the existing figure, each
     with `name`, `source`, `kva`, `va` or `amps`, `figure_basis` (`measured`
     or `estimated`) and `ran_during_recording` (yes, no, unknown). The
     comparison against the limit shows the supplied credit and a scenario
     without that credit. Any fit uses the no-credit comparison. Spare
     capacity with a credit requires a new qualifying peak derived from
     the demand record without the removed loads. The requested total
     credit cannot exceed the recorded demand before adding the 25% margin.
   - Every load the job adds to this board, not only the ones the printed
     study lists. Check the one-line and the board's own schedule for added
     breakers the study left out, and add them as new loads.
3. For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).
4. Write them to a JSON file and run it. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate existing-plus-new-load --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools existing-plus-new-load` includes a sample input in `example` and an example.
5. Give the answer first, exactly as it came back: fits, MARGINAL, or does not
   fit, with the amps and percent as counted and at the heavy end. Then the
   limit and which limit. For MARGINAL, say each reason and what clears it.
   If phase current is unresolved, leave out the totals and the comparison bar.
6. When you are checking a printed study, say whether the "as the study counts
   it" total matches the sheet's printed total. A mismatch is an RFI item.
7. Say every warning. Offer what-ifs: a load marked continuous, the connected
   figure in place of the design's derate, another load added.

## If they want to know why

The meter already told you what the building pulls; 220.87 lets you use that
in place of a calculated load, with 25 percent on top for what the meter might
have missed. The catch is what went into the figure. A power study in kW with
the power factor "assumed" is a guess at the amps. A three-phase total is the
average phase, and the breaker trips on the heavy one. A month recorded in the
fall can miss the chillers. So the tool runs the study's own numbers, then runs
them again the way this pack runs a raw recording, and tells you when the fit
depends on the study's assumptions.

Then show them the code: `src/ohmni_calc/calc_existing_plus_new_load.py`.

## What it will not do

- It will not read meter data. Raw readings go to `load-study`.
- It will not take a figure that is more than four times the rating; that is a
  unit slip.
- It will not credit a load that was not running when the figure was recorded,
  or let a design demand figure sit over its connected figure.
- It will not check the bus, the main's trip setting, the conductors'
  terminals, the neutral, the fault current, or the 240.4 and 230.90
  protection the rule also requires.
- It will not read notes or comments.

## Tables it uses

`load_study_rule` (checked against the printed NFPA 70-2017 on 2026-11-20 and NFPA 70-2023 on 2026-12-10),
`load_study_continuous_new_load`, `load_study_power_factor`,
`load_study_phase_allowance`, and on a year of coarse data
`load_study_coarse_raise`.
