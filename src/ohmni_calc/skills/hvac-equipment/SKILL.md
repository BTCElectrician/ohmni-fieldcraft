---
name: ohmni-hvac-equipment
description: Work out with an electrician the branch circuit for one air conditioning or refrigeration unit (wire, maximum breaker or fuse, disconnect, ground) by running the Ohmni hvac-equipment calculator and showing the worksheet and a picture. Use when they ask what wire or breaker a rooftop unit, condenser, heat pump, chiller, or compressor needs, or whether what they have fits the nameplate MCA and MOCP.
---

# Air conditioning and refrigeration circuit

## What it answers

For one air conditioning or refrigeration unit on one supply circuit, single-phase or three-phase, 600 volts and under: the smallest branch wire, the most the breaker or fuse may be, the disconnect amps and horsepower, and the equipment ground. It works from the nameplate MCA and MOCP when the plate has them, and from the compressor's rated-load current (RLA) or branch-circuit selection current (BCSC) and the fan amps when it does not. It checks a wire, breaker or fuse, or disconnect they already have: PASS, MARGINAL, or FAIL.

Its rules are written in `contracts/hvac-equipment.md`. That page is the whole agreement.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what the unit is and what the nameplate says. Take it the way they say it: "RTU, 480 three-phase, MCA 28.5, max fuse 45." One unit, one supply circuit. A window unit, a PTAC, or anything on a cord and plug is not this tool. Two or more units on one feeder is motor-feeder.
2. Ask only for what's missing, one or two things at a time:
   - Volts (`volts`) and phase (`phase`). A plate marked "208/230" runs on either: ask which the job supplies, 208 or 230, and read the row for that voltage. "208/230" itself is refused.
   - The MCA (`mca`) and MOCP (`mocp`) off the plate, both or neither. If the plate prints two of each, like "45/41", ask which row matches the job: the heat kit installed and the voltage. A slash is refused.
   - What the maximum is marked for (`mocp_marking`): "max fuse" (fuse only) or "max fuse or HACR breaker". Give it the way the plate prints it: "MAX FUSE OR CKT BRK", "max fuse/bkr" and "CB" read as a breaker allowed. "MFA" on a ductless or VRF plate reads as a fuse or an HACR breaker of that size. A plate that names only a breaker ("Maximum Circuit Breaker", "Max. Breaker") is breaker only: no fuses. "MOCP" or "Maximum Overcurrent Protection" alone doesn't say, so ask them which. If they don't know, leave it out: the device check comes back MARGINAL and asks them to read it.
   - No MCA on the plate: the compressor RLA (`compressor_rla`), the BCSC if it shows (`compressor_bcsc`), the locked-rotor amps (`compressor_lra`), and each fan's amps (`fan_amps`). Each fan's horsepower (`fan_hp`) or, on a shaded-pole or PSC fan, its marked locked-rotor amps (`fan_lra`) settles the disconnect horsepower. One per fan, in the same order as the amps; leave a fan's place blank (null) where its plate marks neither, like a blower with only its amps. A fan left blank is estimated from its amps, and a switch that is short only on that estimate comes back MARGINAL, not FAIL.
   - Is each fan single-phase or three-phase (`fan_phase`, one per fan, blanks allowed)? Many three-phase rooftop units and condensers run single-phase condenser fans and blowers, wired line to line; Trane lists them that way. A single-phase fan is read on the single-phase motor tables, which changes the disconnect horsepower.
   - Does the maker's literature give a disconnect size for this row, a full-load and a locked-rotor figure (`disconnect_fla` and `disconnect_lra`, both or neither)? Carrier prints them as "DISC. SIZE FLA, LRA". When they have them, they settle the disconnect outright: no fan estimate, no heater assumption, no range.
   - A unit with electric heat: the heater's marked amps (`heater_amps`), from the row for the heat installed. The disconnect counts it with the motors. Give the RLA and fan amps even when the plate has an MCA: the disconnect needs them. One compressor only; a unit with more than one compressor has an MCA on its plate.
   - Copper or aluminum (`material`)? They have to say it.
   - Are the lugs marked 75 C (`terminals_marked_75c`)? Any lug marked 60 C only (`terminals_marked_60c_only`)?
   - What they have: the wire (`conductor_size`, `conductor_sets`), the breaker or fuse (`device_amps` with `device_type`: fuse, breaker, or HACR breaker), the disconnect (`disconnect_amps`, `disconnect_hp`).
   - Where it runs: `wiring_method`, `location` (rooftop, outdoors, indoors), `length_ft`. On a roof, ask if the pipe is in the sun and how high off the roof (`rooftop_in_sun`, `height_above_roof_in`), and the insulation (`insulation`).
   - The short-circuit current rating off the plate (`sccr_amps`), if it shows.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "480 three-phase, MCA 28.5, max fuse 45, fuse only, copper, lugs marked 75, number 10 in, 45 amp fuses. That what you have?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate hvac-equipment --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools hvac-equipment` includes a sample input in `example`.
5. Give the answer first, in one line. If a check failed, lead with that. "Number 10 copper. Fuses no bigger than 45, and the plate says fuse only, so no breaker."
6. Show the picture (`sheet.svg` in the new result folder).
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The worksheet names each table and when it was checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017). If it prints "TABLE VALUES NOT YET CHECKED," name those tables plainly: they are not checked against a printed code, and they should check them against their own book.
9. Say every warning the calculator returned. Do not drop one, including the reminders about the service receptacle, the GFCI, and the short-circuit current rating.
10. Offer the next move: "Want the voltage drop on that run? Want the wire derated for the roof?"

If the calculator refuses, tell them what it said and ask them the question it names. Do not change a number to get it through, and do not tell them what number would.

## If they want to know why

The maker already did the math. The MCA is 125 percent of the biggest motor in the unit plus everything else, so the wire only has to carry the MCA, with nothing added on top. The MOCP is the most the maker allows in front of the unit, and there's no next size up over it. A plate that marks a size no breaker or fuse comes in, like MOCP 47, leaves the largest standard size under it, 45 amps; the answer shows the marking beside it. "Max fuse" means fuses: a breaker there fails, even an HACR one.

The small-wire limits don't apply here. Number 12 copper on a 30 amp MOCP is allowed on an air conditioner when the wire carries the MCA: Article 440 does the protecting (240.4(G)).

Without an MCA, it works the compressor. The wire is 125 percent of the compressor current, plus the fans. The breaker or fuse is 175 percent of the compressor current plus the fans, rounded down. For one compressor with no fans, 2023 allows the next standard size up (440.22(A) Exception No. 1); 2017 does not. With fans, 2023 takes only the compressor's part up a size, adds the fans, and rounds down; a device up to that comes back MARGINAL, since the code does not settle whether the exception reaches the fans. If the unit won't start on that, up to 225 percent is allowed, and that comes back MARGINAL. The disconnect is 115 percent of the rated-load currents added up, and its horsepower comes from the motor tables, using the locked-rotor amps. If the MCA is bigger than the motors account for by an amp or more, there's a heater or something else inside it, and the disconnect has to count that too (440.12(B)); the worksheet gives a range and asks for that load's amps. Give the heater's amps and it counts them, and the range goes away. Under an amp over is just the maker rounding the MCA up, and the worksheet says so.

A fan whose plate gives neither its horsepower nor its locked-rotor amps is estimated from its amps, and that estimate runs high. When the switch is short only because of it, the answer is MARGINAL and asks for the fan's plate; short even with the fan at its running amps, it fails.

A single-phase fan on a three-phase unit is read on the single-phase tables at the line-to-line voltage. Over 240 volts those tables have no column, so the 230 volt column is scaled by the voltage, and the worksheet says that is inferred. Its amps are added to the three-phase totals in full, as if every single-phase fan were on the same two lines: the most one line could carry, since the code doesn't say how a two-line load adds.

When the maker publishes the disconnect size, the worksheet uses it and says so (110.3(B)). That figure already has the 115 percent in it: on every Carrier row checked it is 1.15 times the compressor and fan amps added up. So the switch only has to be at least that many amps, and its horsepower is read straight from the full-load and locked-rotor figures. A figure that comes in under 115 percent of the amps they gave is taken as the plain sum, and the switch is held to 115 percent of it.

Pull a bigger wire than it needs, for voltage drop say, and the ground goes up in the same proportion (250.122(B)). The worksheet does that when they give the wire. In parallel, every raceway gets its own full-size ground (250.122(F)).

NM cable is held to the 60 C column whatever the lugs say. On a roof or outdoors the inside of the pipe is a wet location, so the wire has to be rated wet: plain THHN is refused (most of it is also marked THWN or THWN-2), and NM is not allowed there at all.

On a roof in the sun, the pipe runs hot. Under 3/4 inch off the roof (7/8 inch in a city still on the 2017 code), the wire takes 33 C on top of the outside air. Give the insulation, the ambient, and the height, and the worksheet derates it.

Then show them the code: open `src/ohmni_calc/calc_hvac_equipment.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess the MCA, the MOCP, the marking, the voltage, or the wire material.
- It does not do room air conditioners, window units, PTACs, or anything on a cord and plug.
- It does not do a drive added in the field, a unit with two supply circuits as one, or more than one unit. For several units on one feeder, run motor-feeder.
- It does not do over 600 volts or duty other than continuous.
- It does not work a fan larger than the compressor without the maker's marking.
- It will not say the installation passes inspection.

## Tables it uses

The ampacity table (believed to match Table 310.16 in 2023, Table 310.15(B)(16) in 2017), standard breaker ratings and fuse-only ratings (believed to match 240.6(A)), the terminal rule (believed to match 110.14(C)(1)), the equipment ground table (believed to match Table 250.122), the motor full-load current tables (believed to match Tables 430.248 and 430.250) and locked-rotor tables (believed to match Tables 430.251(A) and (B)) for the disconnect horsepower, and the Article 440 percents (believed to match 440.12, 440.22(A), 440.32, 440.33, and 440.35). All were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the worksheet gives the date. Local amendments run through the pack's local-code checks when they name the town.
