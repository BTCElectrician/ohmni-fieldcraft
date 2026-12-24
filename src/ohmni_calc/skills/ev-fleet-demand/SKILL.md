---
name: ohmni-ev-fleet-demand
description: Size the feeder and transformer for a fleet depot or DC fast charging site with an electrician, with and without an energy management system, by running the Ohmni ev-fleet-demand calculator and showing the worksheet and a picture of both cases. Use when they ask about a bus or truck depot, a fast charging plaza, a feeder for a bank of chargers, or what transformer a charging site needs.
---

# EV fleet and fast charging site

## What it answers

The feeder device, feeder wire and transformer size for a site of chargers, two ways: every charger in full with no management, and with an energy management system holding the site to its setpoint. It can check a transformer that is already there, and whether the setpoint still gives the fleet enough energy overnight.

Each charger counts at its input, times 1.25 as continuous load (believed to match 625.41 and 625.42), at least 7,200 VA each in NEC 2023 (220.57). Without management there is no demand factor. With management, the setpoint is the EV load (625.42; 625.42(A), 750.30 and 220.70 in NEC 2023), and that is the only diversity it takes. The feeder is 1.25 times the continuous load plus the rest (believed to match 215.2(A)(1)(a) and 215.3). The transformer is 1.732 x volts x the highest line current / 1000, then the next size in the list. All code values are from memory and unverified.

## Work it out with them

1. Ask what the site is: "Bus depot, 480 three phase. Four 150 kW fast chargers and 24 Level 2 for the overnight vans."
2. Ask only for what is missing:
   - `phase` and `volts` of the feeder or transformer secondary.
   - `charger_groups`: one entry per kind, each with `name`, `count`, `kind`, `phase`, `volts` and the INPUT off the plate. DC fast needs `output_kw` too. Ask which line of the plate they are reading; 150 kW is usually the output. If the charger's voltage is a little under the system's (208 on 240, 240 on 277), the tool asks: a dual 208/240 plate runs at the system voltage, so give that voltage and the amps at it; if a buck or step-down transformer feeds it, give `behind_transformer` yes. At another level (208 on 480) it takes a transformer as there and says so; that transformer is not checked.
   - `other_load_amps`: anything else on the feeder, in amps on its heaviest line. Zero if nothing. If not zero, `other_load_continuous`.
   - `management`, if any: `setpoint_amps`, or `setpoint_kva`, or `setpoint_kw` with `setpoint_power_factor`.
   - `material`, and `terminals_75c` if the gear is marked 75 C.
   - `largest_wire_size` only if the job allows wire bigger than 600 kcmil (up to 1000 kcmil). Unsaid, the tool picks the common sizes up to 600 kcmil, in parallel sets where one wire will not do: this pack's choice, not code.
   - Optional: `transformer_kva` already there; `energy_needed_kwh` and `charging_window_hours` together, the kWh the fleet puts into the vehicles each night and how long they sit.
3. **Read the inputs back and get a yes.**
4. Write the inputs to a JSON file and run the calculator.

   ```bash
   uv run fieldcraft calculate ev-fleet-demand --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools ev-fleet-demand` includes a sample input in `example`.
5. Give the answer first: both cases side by side. Then the wire for each and the transformer loading. Say the number of sets, and the bigger size it names if fewer sets would suit the crew or the gear. If nothing fits under the limit, the tool says so: offer to allow bigger or split the feeder.
6. Show the picture and say every warning. The transformer one matters: hours at full output keep it hot, and the chargers make harmonics.
7. Offer what-ifs: a lower setpoint, more hours on the chargers, a second feeder.

## If they want to know why

A fleet is the worst case for diversity. The trucks all come back at the end of the shift and all plug in. So without a system that holds them back, every charger counts in full. The energy management system is what earns the smaller feeder: it will not let the site pull more than its setpoint. The energy check makes sure that smaller number still fills the trucks by morning.

Then show them the code: open `src/ohmni_calc/calc_ev_fleet_demand.py` and `src/ohmni_calc/ev_common.py`.

## What it will not do

- No demand factor without an energy management system.
- It does not size each charger's branch circuit (`ev-branch-circuit`), voltage drop, derating, fault current or harmonics.
- It does not pick a K-rated transformer or a margin; it names the question for the engineer and the utility.
- At 1000 A and up on 480Y/277 V it warns that the feeder needs ground-fault protection of equipment (believed 215.10), and at 1200 A and up arc energy reduction (believed 240.87). It does not size either.
- The energy check is on the safe side: the chargers' VA added, and under management the setpoint taken as watching the whole feeder. The feeder and transformer take the other load on top of the setpoint. Ask which the energy management system watches.
- For charger losses it takes the larger of the pack's 1.10 kVA per kW floor and the worst input over output on the job's own plates, never less than 1.10. For a group with no output given, ask for the charger maker's efficiency and power factor.
- It works from average power, the kWh over the hours: every vehicle plugged in the whole time, no taper near full. Ask when the vehicles come in and leave.
- NEC 2026 is not keyed: like 2020, it is worked on the 2017 and 2023 tables, the stricter shown, and held.
- It will not say the installation passes inspection.

## In the City of Chicago or a DuPage County town

Pass `jurisdiction`. The town's feeder wire and aluminum rules are checked against each feeder.

## Tables it uses

From `calc_continuous_load.py`: `continuous_load_factor` (the 1.25, checked). From `ev_common.py`: `ev_continuous_load`, `ev_common_wire_sizes` (a pack choice, not code), `ev_large_device_rules`, `ev_evse_load_minimum_va`, `ev_adjustable_setting`, `ev_load_management`, `ev_nameplate_ranges`. Its own `ev_fleet_energy` (a pack floor, not code). From `tables.py`: standard devices, ampacity, terminal temperature; from the transformer calculator: `transformer_kva_standard`. Every EV table is unverified.
