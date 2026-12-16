---
name: ohmni-load-study
description: Work out with an electrician whether an existing service or feeder can take a new load, from real meter data (the utility's interval data, a recorder's export, or twelve monthly billing demands), by running the Ohmni load-study calculator and showing the worksheet and a chart of the demand on the highest phase with the 1.25 line, the new total, and the limit. Use when they ask "can this service take another load," about a load study, meter or recorder data, utility interval data, or adding a load to an existing service or feeder.
---

# Load study

## What it answers

One question: does the new load fit. It takes the highest 15 minute demand on the highest loaded phase, adds what the meter did not see, times 1.25, plus the new load (times 1.25 when it is continuous), against the rating of the service, or the conductor ampacity when it is lower. A feeder is always checked against its conductors. That is the method the code gives for existing loads (believed to match 220.87; check your book). The 1.25 on a continuous new load is this pack's reading of the feeder and service rules.

The arithmetic was never the problem. What goes into it was. So before a fit is clean the data has to answer two questions.

**Are the numbers the right size.** A recorder reads whatever its CT ratio tells it, and half scale draws a believable curve. Its reading at the time the clamps were read has to come within 15 percent of the clamps. On kW with no power factor given, the study is worked at 0.80, the high side, so clamps that read lower are a better power factor and pass, as long as the power factor they imply stays at 1.05 or under. A utility meter needs no clamps. If supplied, timed clamps must pass the same check. A disagreement leaves the phase split unmeasured. Verify the utility multiplier, time, power factor and clamp readings.

**Are they all there.** A hole is a gap in the times or zeros the rule calls a hole. A numeric reading with an unreadable timestamp can hide a higher peak even outside those gaps. Recover the timestamp and rerun if it could raise the peak. Keep an established failure. One rule reads every source the same, utility or recorder, service or feeder, solar or not: a zero is a reading unless it could hide the peak. A zero is routine when that weekday reads zero at that time of day on most of its dates, like a shop closed Sundays, a quiet building at night, or a lighting service by day. A zero is a hole when it falls in the busy hours and is not routine, when it is not routine and sits beside a window near the peak, when its stretch runs over 7 days, or when a day or more at zero runs to the end of the recording with a zero in it that is not routine. Over 7 days or to the end, the whole stretch is the hole; otherwise only its part that is not routine, so the weekend beside a holiday stays readings. A hole is an outage, a lead off, a low cutoff, a utility's fill, or the load switched off. A dark or half-dark day, zeros on half or more of a date's busy hours on a date with zeros that are not routine, is a day the load never fully came on: it counts toward the recording, and it is always MARGINAL, since a recorder or data that was off that day could hide the peak there. A day with half or more of its busy hours missing is MARGINAL too, whatever the days beside it read. On a recorder the way out includes giving 30 days of the recording that leave that day out. A season off, over 7 days at zero, is cleared by recording 30 days in the season it runs and giving what was not running as `load_not_running_amps`, or by the twelve monthly bills: bills take a season off when two or more months at zero sit together as one run (it may wrap from December to January) and two or more months are live, and a step names the months off. Any other month at zero on the bills is refused. Zeros outside the busy hours that are not routine are named in the answer with a warning that a load that ran only in those hours is not in the number; the verdict does not move. A reading under zero with on-site generation is the building sending power out, and it counts. A hole could hide the peak three ways: right beside a window near the peak; half or more of a day's busy hours not covered, missing or at zero that is not routine; or holes over 1 percent of the busy hours. A hole at three in the morning in a building that peaks at three in the afternoon does not matter. A day or more of one value, and a copied week, are doubts too.

Use a full year of maximum-demand data, 12 monthly demand bills covering the full year, or a separately qualifying recording of at least 30 days when annual data is unavailable. The tool can show the arithmetic for a partial annual record with at least 350 days and 95 percent coverage. The annual check stays open until the full year is accounted for.

Every answer says fits, MARGINAL, or does not fit, with the total against the limit and which limit; the peak, when, and in what time zone, with the next two highest days; the highest phase and where its allowance came from; whether the scale was checked and against what; how much was recorded, which way, and where the holes are; the largest new load that fits, withheld when the timed comparison fails or an unplaced reading could raise the peak; and what it does not check.

A doubt turns a fit into MARGINAL, and every MARGINAL reason names how to clear it: clamp the phases while it records, record again, get those hours from the utility or run it on the twelve monthly bills, give the generation's rating, get 15 minute data. A feeder short of 30 days is sent to the meter that serves it, if it has one, or to 30 days of recording. A failure stays a failure.

**What nobody measured is worked at its worst case.** Three figures are this pack's own where nothing measured them, and they stay the working numbers you see: the split between the phases (10 percent, 25 on a 120/240 service and at 220 to 250 V three-phase), the raise for hourly or half-hour data (15 or 10 percent), and 0.80 as the power factor on kW. Each also has a worst case, this pack's own and unverified: every amp on one phase (3 times the average on three-phase, 2 times on 120/240); the 15 minute peak 4 times an hourly demand and 2 times a half-hour one; a power factor of 0.50. The total is worked again at the worst case. A job fits clean only if it fits there. Over there and under the limit at the figures is MARGINAL, and the answer leads with the reading that settles it: clamp the three phases at a busy hour; get 15 minute interval data, or bills on a 15 minute demand (clamps do not settle this one); give the power factor off the bill, or readings in kVA or amps. A power factor nobody gave also has a light end of 1.0: over the limit at 0.80 and under at 1.0 is MARGINAL, not a failure. So nearly every job without clamps, on hourly data, or on kW with no power factor reads MARGINAL until they give that reading. That is on purpose. A power factor given over 0.95 is worked at 0.95 unless clamps agree with it. On timed kW data with no power factor, clamps read at 60 percent of the peak or more set the power factor: the study is worked at the one they imply, capped at 1.0, because the clamps measured the amps.

**Fits only at the recorded scale.** When the utility meter or recorder reads under the clamps at the clamp time, inside the 15 percent, and the job fits on the recording but not at the clamps' scale, it is MARGINAL with both numbers. Generation added back and `load_not_running_amps` are not raised.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they have. Take it the way they say it: "I hung a recorder on the main for a month, 480 three phase, 800 amp service, adding a 100 amp RTU."
2. In the first questions, before anything else, ask for the three readings that decide whether a fit can be clean, with one line of why each:
   - The clamp readings on every phase at a busy hour, and when they took them: "Nobody knows how the load splits between the phases until it is clamped, and the worst case is all of it on one."
   - The demand interval of the data or the bills: "Hourly or half-hour demand can hide a 15 minute peak up to 4 times as big; 15 minute data cannot."
   - For kW readings, the power factor off the bill, or readings in kVA or amps instead, or clamps read near the peak while it records: "kW does not say the amps; at a poor power factor the same kW is a lot more current."
3. Ask only for what else is missing, one or two things at a time. Pass every value the way they gave it.
   - `data_source`: "utility" for the revenue meter's interval data or the bills, "recorder" for a logger they or someone hung. Ask whether the utility has a year of interval data; the 30 day way is only for when it does not.
   - The data, one way only: `readings` with `timestamps`; or `csv_path`, `column`, `time_column`, and `date_column` when the date and clock time sit in two columns; or `monthly_demands` (the highest demand at any hour, not the on-peak figure) with `demand_interval_minutes` off the bill, 15, 30, or 60.
   - `units`: amps, kW, kVA, kWh, or kVAh.
   - If the bill shows a meter multiplier, ask whether the utility's export has it applied. The export is taken at face value.
   - For a recorder's kW or kVA on three-phase or a 120/240 service: `readings_cover`, "total" or "one phase". "Three phase" names the service and is refused.
   - For a recorder: tell them up front to clamp every phase near the busiest hour of the building's day, while it records, all together, in amps: `phase_amps`. Clamps at light load mean a second trip. When they read them: `clamp_time`. If it sat on one leg: `metered_phase`, 1, 2, or 3 in the order they read the clamps. Clamps near the peak set the phase allowance; clamps at light load check the scale only, and on one leg they leave the fit MARGINAL until they clamp again near the peak. A dead phase on the clamps is a reading, so a zero is fine; all zeros, or a zero on the metered leg, is refused.
   - Whether every load on the service passes through where the meter or recorder sat.
   - `onsite_generation_or_peak_shaving`: did solar, a generator in parallel, or a battery run, yes or no. Always ask. If yes, its rating as `onsite_generation_kw`. The 30 day way with generation is refused; a year of utility data is the way through.
   - `load_not_running_amps`: what was not running while it recorded, in amps: the bigger of the heating or cooling load in the off season, anything down for repair, any empty space. Zero says the building was in use with its big heating or cooling load running. The calculator asks for it on the 30 day way.
   - `service_or_feeder`. `rating_amps`, read back. For a feeder, `conductor_ampacity_amps` too, and whether it has a utility meter of its own, like a tenant feeder behind a meter stack: that meter's year of data is the way through.
   - `phase` and `volts` line to line. On a two-wire service `phase_amps` is one clamp reading. `power_factor` as a decimal for kW, if they know it.
   - The new load, one form only: `new_load_amps`, `new_load_kva`, or `new_load_kw`, with its own `new_load_power_factor` for kW, `new_load_phase` for kVA or kW on three-phase, and `new_load_volts` for a single-phase load on a system with more than one voltage. `new_load_continuous`, yes or no.
4. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).**
5. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself, and never fill an input they didn't give.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate load-study --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools load-study` includes a sample input in `example`.
6. Give the answer first, the headline exactly as it came back, then the total against the limit and which limit. Every number you say comes off the worksheet. For MARGINAL, say each reason and what clears it.
7. Show the picture (`sheet.svg` in the new result folder). The blue curve is the demand on the highest phase, and its peak is the answer's figure.
8. Walk the worksheet only as far as they want. Say every warning. Do not drop one.
9. Offer the next move: clamp the phases, get the utility's year or the twelve bills, record again, add the load that was not running. Rerunning costs a second.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. The meter tells you what the building really does, but only if the meter is right and the data is all there. A recorder with its CT ratio set wrong draws a nice curve at the wrong height, so you check it with a clamp at a time you wrote down. A utility file with the afternoon peak missing, or filled with zeros, looks like a quiet building. A month recorded in April with the chiller off misses the biggest load, so you add that load in by hand. A battery shaving the peak hides what the building pulls, so you add its rating back. And kW tells you the whole building split evenly while the breaker trips on the heaviest phase, so the heavy phase is taken over the average unless the clamps say how far.

Then show them the code: open `src/ohmni_calc/calc_load_study.py`, and `contracts/load-study.md`, the page it is built to.

## What it will not do

- It will not do the math in its head or let you do it.
- It will not take readings with no times, or readings farther apart than 60 minutes.
- It will not take the inputs that were taken out on purpose: `interval_minutes`, `start_time`, `conductor_size`, `conductor_material`, `conductor_sets`, `highest_phase_percent_over_average`, `meter_on_highest_phase`, `recorded_in_peak_season`. Each is refused with the reason and what to give.
- It will not give a clean fit while a doubt stands, and it never leaves a doubt without saying how to clear it.
- It will not count a hole as load: a zero in the busy hours at a time the building does not usually read zero, a zero beside the peak, a stretch at zero over 7 days, or a dead tail. It will not run the 30 day way with on-site generation.
- It will not apply a meter multiplier. The utility's export is taken at face value.
- It will not check a feeder against its breaker alone.
- It will not read a file with two columns of one name, or bills with a lone month at zero (a season off, two or more months together in one year of bills with two or more live, runs; more than twelve months with a zero in them is refused: give the latest twelve).
- It will not read notes or comments.
- It will not size the overcurrent device, the conductors, or the bus, check the fault current, the neutral, or the overload protection, or credit a load coming out.

## In the City of Chicago

When the job is in the City of Chicago, pass `jurisdiction` "chicago". Chicago adopts Article 220 without change, so 220.87 and every number stand. The answer adds Chicago's 110.12(D): whoever adds the load is responsible for the adequacy of the service after it. For a service or feeder rated 400 A or more, or over 240 V to ground, it adds 215.5: Chicago wants plans with load calculations before the permit. Ask whether the job is in the city limits. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. Chicago limits a service to 4,000 A: a service rated over that fails, and a load that would push past it takes two or more services, not a bigger one. A service over 1,200 A is a special service, and the answer says what that brings.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the service: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and the town's service rules (service raceway, minimum service size) are said in the answer. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## Tables it uses

`load_study_rule` holds the 1.25 on the existing peak, the 15 minute window, the 30 days, and the 12 months of bills (believed to match 220.87; check your book). The rest are this pack's own figures, not code values, and you say so: `load_study_continuous_new_load` (1.25), `load_study_phase_allowance` (10 percent, 20 on 208Y/120 three-phase, 25 on a 120/240 service and at 220 to 250 V three-phase, clamps used at 60 percent of the peak), `load_study_scale_check` (15 percent, and an implied power factor of 1.05 on kW with no power factor given), `load_study_year` (350 days and 95 percent to preview a partial annual dataset), `load_study_holes` (the 1.5 gap line, a routine zero on more than 50 percent of a weekday's dates and 3 at least, 7 days at zero whatever the schedule, 24 hours at zero to the end, 10 percent beside the peak, the busy hours and their 1 percent, half a busy day missing, bridging, 24 hours frozen, 60 minutes coarsest), `load_study_coarse_raise` (10 and 15 percent), and `load_study_power_factor` (0.80, worked no higher than 0.95), and `load_study_heavy_ends`, the worst case of each figure nobody measured (every amp on one phase, 3 times or 2 times the average; the 15 minute peak 4 times an hourly demand or 2 times a half-hour one; power factor 0.50, with a light end of 1.0), and `load_study_bills_season` (2 months at zero in one run, 2 live months). If the worksheet prints "What to confirm on this job," explain which assumptions or references still need job evidence.
