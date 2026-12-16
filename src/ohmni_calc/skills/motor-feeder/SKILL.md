---
name: ohmni-motor-feeder
description: Work out with an electrician one feeder to several motors, compressors, and marked units (feeder wire, most the feeder breaker or fuse may be, ground) by running the Ohmni motor-feeder calculator and showing the worksheet and a picture. Use when they ask what feeder or main breaker a motor control panel, a pump room, a mechanical room, or a group of rooftop units needs, or whether the feeder they have fits.
---

# Motor feeder

## What it answers

For one feeder to motors, hermetic compressors, units with a nameplate MCA and MOCP, and other loads, single-phase or three-phase (a three-phase feeder may carry single-phase motors too), 600 volts and under, continuous duty: the 430.24 load the feeder wire has to carry, the smallest feeder wire, the most the feeder breaker or fuse may be, and the equipment ground. It checks a feeder wire and breaker or fuse they already have: PASS, MARGINAL, or FAIL.

Its rules are written in `contracts/motor-feeder.md`. That page is the whole agreement.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what the feeder serves. Take it the way they say it: "Three pumps, 25, 30, and 30 horse, 460, on fuses." Every motor's own branch is its own circuit: run motor-circuit or hvac-equipment for each one.
2. Ask only for what's missing, one or two things at a time:
   - Volts (`volts`) and phase (`phase`). On a three-phase feeder a motor may be single-phase: give that row `phase` 1, and the lines it is on if they know them (`lines`: A-B, B-C or C-A line to line; A-N, B-N or C-N line to neutral). A 115 V motor on 208Y/120 is line to neutral (`motor_volts` 115). Without the lines, the wire is sized with every single-phase motor on the same line, the most it could be, so it may come out bigger than it needs; the breaker or fuse maximum is the least any arrangement allows, and a device above it up to the stacked figure is MARGINAL until they give the lines. Ask for the lines when the feeder matters. Compressors, units and other loads stay on the feeder's own supply.
   - A motor rated a little under the system: its nameplate volts (`motor_volts`), like a 200 V motor on 208 V. It reads its own column of the motor table. A motor voltage that doesn't belong on the feeder is refused.
   - Each motor (`motors`): horsepower (`hp`), kind (`motor_type`: squirrel cage, energy efficient, or wound rotor; three-phase must say it), and what protects its branch (`branch_device`: inverse-time breaker, dual-element fuse, non-time-delay fuse, or instantaneous-trip breaker). An instantaneous-trip breaker behind a fused feeder needs the fuse kind in `feeder_device`: dual-element or non-time-delay. A motor on a drive gives the drive's rated input amps (`drive_input_amps`) and the breaker or fuse the drive maker calls for (`branch_device_amps`).
   - Ask if any motor is slow (under 1,200 rpm) or built for high torque. That one counts at its nameplate amps, not the table (430.6(A)(1)): `low_speed_or_high_torque` yes, or its `rpm`, and its nameplate amps (`nameplate_fla`). A design D motor has to say yes or no. A shaded-pole or PSC fan or blower (single-phase) also counts at its nameplate amps: name it in `motor_type` and give `nameplate_fla`; its horsepower can be left off. Any other motor is the table, and the calculator refuses a nameplate figure, service factor or amps with no horsepower, and says why.
   - Each compressor with no MCA (`compressors`): its RLA (`rla`), and BCSC if it shows (`bcsc`).
   - Each unit with a nameplate MCA and MOCP (`mca_equipment`): `mca` and `mocp`. Do not list its fans again; they are inside the MCA. If the maker's sheet gives the compressor RLAs and fan amps, take them too (`compressor_rla`, `fan_amps`): the feeder device is then worked from them, and is often a size larger than from the MCA alone.
   - Anything else on the feeder (`other_loads`): amps, whether it runs three hours or more (`continuous`), and whether it is electric heat (`electric_heat`).
   - Things that never run together, like heat and cooling: give them the same `interlock_group` word on each row in that group.
   - The feeder device kind (`feeder_device`: breaker or fuse) and copper or aluminum (`material`). Lug marking (`terminals_marked_75c`).
   - What they have: feeder wire (`conductor_size`, `conductor_sets`) and the feeder breaker or fuse (`device_amps`). Wiring method, length, location if they have them.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).**
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate motor-feeder --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools motor-feeder` includes a sample input in `example`: Annex D Example D8.
5. Give the answer first, in one line. If a check failed, lead with that. "1/0 copper. Feeder fuses no bigger than 175."
6. Show the picture (`sheet.svg` in the new result folder).
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The worksheet names each table and when it was checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017). If it prints "TABLE VALUES NOT YET CHECKED," name those tables plainly.
9. Say every warning the calculator returned. Do not drop one.
10. Offer the next move: "Want each branch worked? Want the voltage drop on the feeder?"

If the calculator refuses, tell them what it said and ask them the question it names. Do not change a number to get it through, and do not tell them what number would.

## If they want to know why

The feeder wire carries 125 percent of the biggest motor plus the rest at 100 percent. A unit with an MCA counts at its MCA. Continuous other loads count at 125 percent. If heat and cooling never run together, only the bigger choice counts for the wire.

The feeder breaker or fuse is different. It starts from the biggest branch breaker or fuse any one motor could have, the code maximum for that branch, not the one installed. Add the full-load amps of every other motor and the other loads, then round DOWN to a standard size. That's Annex D Example D8: 110 amp fuse for the 25 horse plus 40 and 40 for the two 30s is 190, so 175.

A unit with an MCA is a range. Its running current is somewhere between the MCA divided by 1.25 and the MCA. The worksheet gives the device at the light end, and a device up to the heavy end is MARGINAL: it holds only if the units draw their MCA.

If their feeder wire is bigger than it has to be, the device may be based on the wire's ampacity instead (430.62(B)), and the ground goes up in proportion with the wire (250.122(B)).

A single-phase motor on a three-phase feeder only loads its own lines. The wire and the device are worked on the most heavily loaded line, and the 125 percent goes on the biggest motor on that line.

An instantaneous-trip breaker (an MCP) doesn't count at its setting. For the feeder it counts at what Table 430.52 allows for the feeder's own device: 250 percent behind a feeder breaker, 175 behind dual-element fuses, 300 behind non-time-delay fuses, then the next size up (430.62(A) Exception No. 1). EEPower's example: a 100 horse at 124 amps behind a feeder breaker counts as 350, plus the 50 horse's 65 is 415, so 400.

Interlocked loads count one at a time for the wire but all together for the device, because 430.62 has no interlock exception. When that puts the device over the wire, the worksheet warns: the device still has to protect the wire.

The device can't be smaller than what the loads draw running: motors at their table current, units at MCA/1.25 (or their compressor and fan amps), everything else at its amps. Under that, it fails. The 125 percent is for the wire, not the device.

Sometimes no standard size fits: the most the device may be rounds down under what the loads draw. The answer says so plainly instead of printing a size that would fail, and gives the ways on: the units' compressor and fan amps, a bigger feeder wire so 430.62(B) sets the device, or the next size up as MARGINAL for them or the inspector to judge.

The terminal column: #14 to #1 is held to 60 C on any feeder unless every lug is marked 75 C (110.14(C)(1)(a)). When the lugs weren't said and a smaller wire would do at 75 C, the answer says so: tell them to read the lugs.

Then show them the code: open `src/ohmni_calc/calc_motor_feeder.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess horsepower, voltage, the motor type, the branch device, or the wire material.
- It does not do 430.26 demand factors, feeder taps, motor control centers, duty other than continuous, multispeed, synchronous or DC motors, single-phase compressors, units or other loads on a three-phase feeder, or over 600 volts.
- It does not size the neutral, and it does not do a motor short-circuit protector.
- It does not size each motor's branch. Run motor-circuit or hvac-equipment for each.
- It will not say the installation passes inspection.

## Tables it uses

The motor full-load current tables (believed to match Tables 430.248 and 430.250), the short-circuit device percents (believed to match Table 430.52(C)(1) in 2023, Table 430.52 in 2017), the Article 440 percents for a compressor (believed to match 440.22(A)), the feeder percents (believed to match 430.24, 430.62, and 430.63), the ampacity table (believed to match Table 310.16 in 2023, Table 310.15(B)(16) in 2017), standard breaker and fuse-only ratings (believed to match 240.6(A)), the terminal rule (believed to match 110.14(C)(1)), and the equipment ground table (believed to match Table 250.122). All were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the worksheet gives the date. Local amendments run through the pack's local-code checks when they name the town.
