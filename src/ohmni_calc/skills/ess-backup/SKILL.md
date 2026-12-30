---
name: ohmni-ess-backup
description: Work out with an electrician how many hours a battery runs a list of critical loads, whether its inverter carries them running, and whether it can start each motor or compressor with everything else on, by running the Ohmni ess-backup calculator and showing the worksheet and a picture of the runtime and the hardest start. Use when they ask how long a battery will last in an outage, whether the battery can start the walk-in or the well pump, what goes on the critical loads panel, or sizing battery backup.
---

# Battery backup runtime and starting

## What it answers

How many hours the battery runs the critical loads, three ways: with every load on at once, at the hours a day each one really runs (the average day), and if the outage starts just as the loads come on together, the soonest it can run out at those hours. Whether the inverter's continuous rating carries the running load. Whether its surge rating can start each motor with all the other loads running. It starts from the battery's usable kWh, how full it is when the power goes out, and the loss turning DC into AC. It counts no solar recharge unless they give it.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what has to stay on when the power goes out. Take it the way they say it: "the walk-in, the lights, the network rack and the sump pump."
2. Ask only for what's missing, one or two things at a time:
   - The battery's size **in kWh** (`battery_kwh`). Is that the usable figure off the data sheet, or the total on the label (`kwh_basis`: `usable` or `total`)? Not said, it is taken as the total and the usable share comes off. If they only have amp-hours, take the amp-hours and the battery voltage (`battery_amp_hours`, `battery_volts`). A figure in kW is power, not energy; ask again.
   - Lithium or lead acid (`chemistry`)? Sets the usable share when they give the total and no depth of discharge (`depth_of_discharge_percent`).
   - How full is it when the outage hits (`charge_at_outage_percent`), **in percent of its usable energy**? A must-have. Backup only: 100. A battery that also shaves peaks or runs the building every day may sit at its reserve setting. Ask whether that reserve is percent of the usable energy or of the total. If it is of the total, or they don't know, give the battery as its total kWh: the calculator works both readings, uses the smaller, and comes back MARGINAL until it is settled.
   - The inverter's continuous rating in kVA or kW (`inverter_kva` or `inverter_kw`), its surge (peak) rating (`surge_kva` or `surge_amps`), and how many seconds the surge lasts (`surge_seconds`). Several inverters: give the totals. Its efficiency only if the data sheet gives one: `discharge_efficiency_percent`, or `round_trip_efficiency_percent`.
   - The backup side's voltage and phase (`backup_volts`, `backup_phase`). A must-have whenever anything is in amps, and always worth asking: without it, single-phase loads cannot be checked line by line.
   - Each critical load, one row in `loads`: a `name`; running kW, kVA or amps (`running_kw`, `running_kva`, `amps`); single-phase or three-phase, and its voltage (`phase`, `volts`); for a single-phase load on a three-phase or 120/240 inverter, which line or lines it is on if they know (`line`: A, B, C, or AB, BC, CA); its power factor if they know it (`power_factor`); hours a day it runs (`hours_per_day`). A single-phase load loads one or two lines of the inverter, not all of them, so a kVA total can look fine while one line is over. The calculator works each line; a load whose line is not given is placed on the worst line at the heavy end.
   - Each motor or compressor (`motor`: yes): the locked-rotor amps off the nameplate (`lra`), or its locked-rotor kVA (`locked_rotor_kva`), or the horsepower and code letter (`hp`, `code_letter`); and how it starts (`starts`: across the line, drive, or soft starter with its current limit as `soft_start_percent`).
   - Solar recharge during an outage, in kWh a day (`solar_kwh_per_day`), only if the solar is on the backup side and keeps running off grid.
   - A runtime they have to hit, in hours (`target_hours`). It passes clean only if the battery lasts that long whatever hour the power goes out. If the average day makes it and the worst start does not, it comes back MARGINAL: ask which loads run together and when, or which can be shed.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).**
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate ess-backup --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools ess-backup` includes a sample input in `example`.
5. Give the answer first, in one line: "About 11.9 hours at the hours you gave, 6.4 with everything on, 7.2 if the outage hits just as everything comes on. The walk-in is the hardest start: 46 of 50 kVA."
6. Show the picture (`sheet.svg`): the three runtimes, the running load against the inverter, and the hardest start against the surge.
7. **Say every default it used, out loud.** The worksheet names each: the usable share, the 90 percent efficiency, the 0.8 power factor, 24 hours a day, across the line. Each is the heavy end, and the data sheet replaces it.
8. Say every warning, especially: no solar counted, cold and age shorten runtime, and an emergency or legally required battery has its own minimum runtime that this does not work.
9. Offer the next move: "Want to see it without the cooler?" "Want to check the battery and solar on the panel?" That is `ess-interconnection`.

## If they want to know why

The battery holds energy, kWh. The inverter turns it into power, kW, and it can only push so much at once. So there are two different limits. Runtime is energy divided by power. Starting is about the inverter: a motor pulls five or six times its running current for a second or two while it comes up to speed, and the inverter has to supply that on top of everything else already running. That short peak is the surge rating, and it only lasts a few seconds.

Then show them the code: open `src/ohmni_calc/calc_ess_backup.py`.

## What it will not do

- It will not do the math in its head.
- It will not take a kW figure as the battery's size.
- It will not count solar it was not given.
- It will not size an emergency (Article 700) or legally required (701) system; it names their runtime rule in a warning.
- It does not work the battery's location, disconnect or fire code limits. Use the [battery installation checklist](../../../../workflows/ess-installation-checklist.md).
- It does not check the inverter's connection to the panel. That is `ess-interconnection`.
- It will not say the system passes inspection.

## Tables it uses

`ess_code_letter_kva_per_hp` (locked-rotor kVA per horsepower by code letter, believed Table 430.7(B) in NEC 2017 and 2023, not yet checked against the printed code) and `ess_backup_defaults` (the pack's own figures, not code values), both added by the calculator. Sources: [storage sources](../../../../calculators/sources/storage-sources.md#ess-backup).
