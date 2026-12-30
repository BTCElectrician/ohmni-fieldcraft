---
name: ohmni-ess-interconnection
description: Work out with an electrician whether solar and battery inverters fit on one panel or switchboard bus under the 100 percent, 120 percent and sum of breakers options, with a power control system setting, on a supply-side tap, or in the backup panel a hybrid inverter feeds, by running the Ohmni ess-interconnection calculator and showing the worksheet and a picture of the bus. Use when they ask whether a battery can go on the same panel as the solar, the 120 percent rule, backfeeding a switchboard, a PCS setting, or how to size a critical loads panel.
---

# Solar and battery on one bus

## What it answers

Whether every inverter backfeeding one bus fits: the main plus 125 percent of all the inverters' rated output current, against the bus (100 percent), against 1.2 times the bus with the source breakers at the far end (120 percent), or the sum of every breaker but the main against the bus. Solar and battery count the same way; both add up. A power control system (PCS) setting counts in place of the inverters it controls in NEC 2020 and later, at 125 percent like an inverter's output. When it does not fit, it lists the ways out with numbers: the main to drop to, the PCS setting that fits, the next bus size, a supply-side tap. It also checks each source breaker against 125 percent of its inverter, a supply-side tap against the service, and the backup (critical loads) panel a hybrid inverter feeds.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what's going on the board. Take it the way they say it: "two 48 amp string inverters and a battery on the 800 amp switchboard."
2. Ask only for what's missing, one or two things at a time:
   - The bus rating and the main breaker (or the breaker upstream on a main-lug board), in amps (`busbar_amps`, `main_amps`). Both are must-haves: read them off the board's label, not the schedule.
   - For each inverter, one row in `sources`: solar, battery or hybrid (`kind`); its **rated maximum continuous output current in amps** off the nameplate or data sheet (`output_amps`); how many (`count`); and the breaker it lands on (`breaker_amps`). A kW figure is refused: kW over volts runs low, so read the amps.
   - Are the solar and battery breakers at the far end of the bus from the main? (`sources_at_opposite_end`). Not said, the 120 percent option comes back MARGINAL until they look.
   - Is the board center fed (the main in the middle of the bus)? A must-have on the load side: a center-fed board outside a dwelling unit does not get the 120 percent option, so the calculator asks rather than assume. If yes, is it in a dwelling unit (`dwelling_unit`)?
   - Is there a power control system limiting the inverters' current at this bus? Its setting in amps (`pcs_amps`), and on each row whether that inverter is under it (`pcs_controlled`).
   - If it is close: what does every breaker in the board but the main add up to (`sum_of_breakers_amps`)?
   - Load side or supply side (`connection`: `load side` or `supply side`)? Not said, it works the load side. A supply-side tap needs the service rating (`service_amps`), the service conductors' ampacity (`service_conductor_ampacity_amps`), and the source disconnect's fuse size (`supply_side_ocpd_amps`). A feeder or tap connection is refused: work the bus that feeder lands in.
   - A hybrid inverter with a backup panel (`backup_panel`): that panel's bus and main (`busbar_amps`, `main_amps`), the inverter's backup output current (`inverter_backup_amps`), its pass-through (bypass) rating (`pass_through_amps`), and any solar landing in that panel (`solar_output_amps`, and `solar_at_opposite_end`).
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "800 amp bus, 800 main, two 48 amp PV inverters on 60s and a 60 amp battery inverter on an 80, at the far end. Right?"
4. Ask which code edition the job is under, or pass the `jurisdiction`. Section numbers moved between 2017 and 2020, and the PCS rule is new in 2020.
5. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate ess-interconnection --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools ess-interconnection` includes a sample input in `example`.
6. Give the answer first, in one line: "995 against 960. Doesn't fit by 35 amps. Drop the main to 700, or cap the inverters at 128 with a PCS."
7. Show the picture (`sheet.svg`). The bar is the main plus what the inverters count; the lines are 100 and 120 percent of the bus.
8. Read every way out. Say which ones need a load calculation (lowering the main), a listed PCS, or the utility (a supply-side tap).
9. **Say where the values come from.** The 125 and 120 percent factors and every section number are **believed to match** the code and have not been checked against the printed book; the worksheet says so under "What to confirm on this job". When they name an edition, the code conclusions come back on hold for that reason. Never call them checked.
10. Say every warning: the battery disconnect, backfed breakers suitable for backfeed (and fastened unless a listed interactive inverter backfeeds them), the labels, every bus up to the service, grid charging as load, and local rules.
11. Offer the next move: "Want the backup runtime? That's ess-backup." "Want the battery checklist for the fire marshal?" Point to the [battery installation checklist](../../../../workflows/ess-installation-checklist.md).

## If they want to know why

A bus is rated for the current the main lets in. Put a backfed breaker on it and current can come from both ends, so a spot on the bus can carry the main's current plus the inverters'. Keep the total under the bus rating and you are safe anywhere on it. Put the sources at the far end from the main and the two currents never stack in the same spot, so the code lets the total go to 120 percent. The 125 percent on the inverter is because it runs for hours at full output: continuous. A battery inverter counts the same as solar, because both can push current at the same time.

Then show them the code: open `src/ohmni_calc/calc_ess_interconnection.py`.

## What it will not do

- It will not do the math in its head.
- It will not take kW for an inverter's output current.
- It will not work a feeder or tap connection; it works the bus.
- It counts a PCS setting at 125 percent in the bus options, the same as an inverter's output current (believed to match; check your book). The power control section's own monitored-current method can allow more; that is the engineer's design, not this calculator. A setting over the inverters' output is refused.
- It will not say a supply-side tap is allowed: the gear maker and the utility decide.
- It does not size the battery, its disconnect, or its location. Runtime is `ess-backup`; location, disconnect and fire code are in the battery installation checklist.
- It will not say the installation passes inspection.

## Tables it uses

`interconnection_busbar_factors` (125 percent of inverter output current, believed 705.60(B) in NEC 2017 and 705.28 in 2020 and 2023; 120 percent of the bus, believed 705.12(B)(2)(3)(b) in 2017, 705.12(B)(3)(2) in 2020 and 705.12(B)(2) in 2023) and `interconnection_code_sections` (the section numbers it prints by edition), both shared with pv-interconnection, and `ess_common_bus_ratings` (a catalog list, not a code value), none yet checked against the printed code. It also reads the standard breaker ratings in `src/ohmni_calc/tables.py`. Sources: [storage sources](../../../../calculators/sources/storage-sources.md#ess-interconnection).
