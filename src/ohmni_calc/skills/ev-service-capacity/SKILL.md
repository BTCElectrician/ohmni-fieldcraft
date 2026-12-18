---
name: ohmni-ev-service-capacity
description: Work out with an electrician how many EV chargers fit on a service or feeder that is already there, from real meter data, with and without an energy management system, by running the Ohmni ev-service-capacity calculator and showing the worksheet and a bar picture against the limit. Use when they ask "how many chargers can this building take," about adding EV charging to a parking garage, workplace or apartment building, or about load management for chargers.
---

# EV chargers on an existing service

## What it answers

How many chargers fit on the service or feeder as it stands. Three answers come back together:

- How many fit with no management: every charger counted in full, at 1.25, all at once.
- How many fit with an energy management system holding each charger to a minimum the owner picks, such as 16 A.
- What the service would need for all the chargers wanted, with no management.

It also gives the largest setpoint the energy management system could run at, and about how many amps each charger gets at that setpoint when they all charge together.

The existing side is the load-study calculator, run as it is. This calculator hands it the meter data untouched and takes back its existing load (highest phase, plus what the meter did not see, times 1.25, believed to match 220.87; check your book), its limit, and its verdict on the data. Every rule in the [load-study skill](../load-study/SKILL.md) applies here: the clamps, the holes, the scale check, the 30 day way, the bills.

Each charger counts as continuous load at 1.25 (believed to match 625.41 and 625.42). In NEC 2023 a charger counts at least 7,200 VA in a feeder or service (believed to match 220.57). With an amp setting turned down and locked so only qualified people can change it, the setting counts instead of the nameplate under NEC 2020 and 2023. Under management the EV load is the system's setpoint (625.42; 625.42(A), 750.30 and 220.70 in NEC 2023). Every one of those values is from memory and unverified.

## Work it out with them

Talk first. It should feel like working the problem with another electrician.

1. Ask what they have: "Garage on a 480 volt, 800 amp service. Owner wants thirty Level 2 chargers."
2. Get the meter data the load-study way. Read the [load-study skill](../load-study/SKILL.md) steps 2 and 3 and ask for the same things, in the same names, inside `existing`. Leave the new load out of `existing`: the chargers are the new load and this calculator puts them in.
3. Ask about the charger, inside `charger`:
   - `kind`: Level 1, Level 2 or DC fast.
   - `phase` and `volts`: how it is connected. If the charger's voltage is a little under the system's (208 on 240, 240 on 277), the tool asks: a dual 208/240 plate runs at the system voltage, so give that voltage and the amps at it; if a buck or step-down transformer feeds it, give `behind_transformer` yes. At another level (208 on 480) it takes a transformer as there and says so; that transformer is not checked.
   - The INPUT off the plate, one way: `nameplate_input_amps`, or `nameplate_input_kva`, or `nameplate_input_kw` with `input_power_factor`. kW on a charger is easy to mix up with the charging output or with kWh. Ask which line of the plate they are reading.
   - For DC fast, `output_kw` too. The input has to be more than the output.
   - If the amp setting is turned down: `adjusted_setting_amps`, and `setting_restricted_access`, yes only if it is locked so only qualified people can change it.
4. `chargers_wanted`: how many the owner wants.
5. `min_amps_per_charger`, if they will use an energy management system: the least each charger keeps while every one charges at once. 6 A is the least a charger takes. Leave it out to skip the managed count.
6. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).**
7. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself, and never fill an input they did not give.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate ev-service-capacity --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools ev-service-capacity` includes a sample input in `example`.
8. Give the answer first, the headline as it came back. Then the setpoint, and the service the full count would need. For MARGINAL, say what load-study left open and what clears it.
9. Show the picture: existing load, the chargers with no management, the chargers managed, against the limit line.
10. Say every warning, the meter ones too. Offer what-ifs: fewer chargers, a different minimum, a bigger service.

## If they want to know why

The existing building is measured, not guessed: the highest 15 minute demand on the highest phase, times 1.25, because the code wants headroom on a number that was only one month or one year. The chargers are not measured, because they are not there yet. So each one counts at its full input, times 1.25, because a car charges for hours and that makes it a continuous load.

Without management there is no discount. Thirty chargers count as thirty, even if the owner swears they will never all run. With an energy management system the system's setpoint is the EV load. The code lets you size to it because the system will not let the chargers go over it. The catch is that each car gets less when they all plug in at once, so the owner has to pick a minimum each charger keeps.

Single-phase chargers on a three-phase service are spread over the three pairs of lines. The calculator takes them in turn and adds the currents the way they really add, so a lopsided count shows up on the highest line.

Then show them the code: open `src/ohmni_calc/calc_ev_service_capacity.py`. It calls `load-study` for the existing side and `ev_common.py` for the charger rules.

## What it will not do

- It will not do the math in its head or fill an input they did not give.
- It will not take a new load inside `existing`. The chargers are the new load.
- It will not apply a demand factor to chargers without an energy management system.
- It will not size branch circuits (`ev-branch-circuit`), feeders to charger panels, or a fleet site's feeder and transformer (`ev-fleet-demand`).
- It does not check the utility's transformer or the utility's rules for added load. Tell them to call the utility.
- It does not check the neutral or fault current.
- At 1000 A and up on 480Y/277 V it warns that the service needs ground-fault protection of equipment (believed 230.95), and at 1200 A and up arc energy reduction (believed 240.87). It does not size either; read them the warning and have them check the book.
- NEC 2026 is not keyed: like 2020, it is worked on the 2017 and 2023 tables, the stricter shown, and held. The worksheet says what changed in 2017, 2020 and 2023.
- It will not say the installation passes inspection.

## In the City of Chicago or a DuPage County town

Pass `jurisdiction` as you would for load-study. The arithmetic is the same. The town's service rules are checked and come back on their own lines.

## Tables it uses

From `calc_continuous_load.py`: `continuous_load_factor` (the 1.25, checked). From `ev_common.py`: `ev_continuous_load`, `ev_large_device_rules`, `ev_evse_load_minimum_va`, `ev_adjustable_setting`, `ev_load_management`, `ev_nameplate_ranges`. From load-study: its own rule tables. From `tables.py`: `standard_ocpd`. Every EV table is unverified. If the worksheet prints "What to confirm on this job," read each item to them.
