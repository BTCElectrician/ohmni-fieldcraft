---
name: ohmni-ev-branch-circuit
description: Size the branch circuit for one EV charger with an electrician (breaker, wire, equipment ground, GFCI and disconnect) by running the Ohmni ev-branch-circuit calculator and showing the worksheet and a picture of the circuit. Use when they ask what breaker or wire a Level 1, Level 2 or DC fast charger needs, or whether a charger circuit they have is big enough.
---

# EV branch circuit

## What it answers

The breaker, wire and equipment ground for one charger on its own circuit, and whether it needs GFCI protection or a disconnect. If they give a breaker or wire they already have, it checks those too.

The charger counts as continuous load: its input times 1.25 (believed to match 625.41 and 625.42, with 210.19 and 210.20). The breaker is the next standard size at or over that. The wire carries the same at the terminal column and is protected by the breaker. A receptacle for EV charging gets GFCI protection for personnel (believed to match 625.54). A charger over 60 A, or over 150 V to ground, gets a disconnect that locks open (believed to match 625.43). Every one of those values is from memory and unverified.

## Work it out with them

1. Ask what they are hooking up: "A 48 amp Level 2 on 208, hardwired, copper."
2. Ask only for what is missing:
   - The charger, inside `charger`: `kind`, `phase`, `volts`, and the INPUT off the plate (`nameplate_input_amps`, or `nameplate_input_kva`, or `nameplate_input_kw` with `input_power_factor`). For DC fast, `output_kw` too. Ask which line of the plate they are reading; the charging output and kWh are not the input.
   - An amp setting turned down: `adjusted_setting_amps`, and `setting_restricted_access` yes only if only qualified people can change it.
   - `connection`: hardwired or receptacle.
   - `material`: copper or aluminum. Never assumed.
   - `only_outlet_on_circuit`: yes. A circuit shared with anything else is refused.
   - `terminals_75c`: yes only if the breaker and the charger are both marked 75 C. Unsaid, 60 C is used at 100 A and under.
   - Optional: `breaker_amps`, `wire_size`, `wire_sets` they already have, and `gfci_provided` for a receptacle. `largest_wire_size` only if the job allows wire bigger than 600 kcmil (up to 1000 kcmil); unsaid, a big DC fast charger gets parallel sets of the common sizes, the same pick as `ev-fleet-demand`.
3. **Read the inputs back and get a yes.**
4. Write the inputs to a JSON file and run the calculator.

   ```bash
   uv run fieldcraft calculate ev-branch-circuit --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools ev-branch-circuit` includes a sample input in `example`.
5. Give the answer first: "60 amp breaker, number 6 copper." Then the ground, GFCI and disconnect lines.
6. Show the picture. Say every warning, especially the maker's instructions and, for two sets or more, whether the charger's and the breaker's lugs take that many wires: the installation manual names the breaker it wants, and that wins if it is bigger.
7. Offer what-ifs: aluminum, 60 C terminals, the setting turned down.

## If they want to know why

A car plugs in and charges for hours. Anything that runs three hours or more is a continuous load, and a breaker carrying a continuous load runs hot, so the code wants it sized at 1.25 times the load. The wire gets the same 1.25 and has to be good at the temperature its terminals are rated for.

GFCI is on receptacles because somebody is plugging and unplugging a cord in a wet parking spot. A hardwired charger has its own personnel protection built in.

Then show them the code: open `src/ohmni_calc/calc_ev_branch_circuit.py` and `src/ohmni_calc/ev_common.py`.

## What it will not do

- It will not size two chargers on one circuit. Power sharing between chargers on one circuit is outside it, even where NEC 2023 allows it under an energy management system or locked settings (believed 625.40 exception).
- It does not use the 7,200 VA floor: that is a feeder and service rule.
- It does not derate for ambient or bundling (`wire-derating`) or check voltage drop (`voltage-drop`).
- It will not pick a breaker the charger's instructions forbid. Read the manual.
- It holds a receptacle MARGINAL over 50 A, over 250 V, or three-phase (believed 625.44). Tell them to hardwire it or check the book and the charger's listing.
- NEC 2026 is not keyed: like 2020, it is worked on the 2017 and 2023 tables, the stricter shown, and held.
- It will not say the installation passes inspection.

## In the City of Chicago or a DuPage County town

Pass `jurisdiction`. The town's wire, aluminum and wiring method rules are checked against this circuit's wire and ground.

## Tables it uses

From `calc_continuous_load.py`: `continuous_load_factor` (the 1.25, checked). From `ev_common.py`: `ev_continuous_load`, `ev_common_wire_sizes` (a pack choice, not code), `ev_branch_rules`, `ev_adjustable_setting`, `ev_nameplate_ranges`. From `tables.py`: standard breakers, ampacity, terminal temperature, small conductor limits and equipment grounds. Every EV table is unverified.
