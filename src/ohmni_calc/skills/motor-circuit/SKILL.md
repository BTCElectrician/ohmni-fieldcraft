---
name: ohmni-motor-circuit
description: Work out with an electrician the branch circuit for one three-phase motor (wire, maximum breaker or fuse, overload, disconnect) by running the Ohmni motor-circuit calculator and showing the worksheet and a picture of the branch. Use when they ask what breaker or wire a motor needs, motor FLA, overload heaters, or whether a breaker, fuse, or wire they have fits a motor.
---

# Motor circuit

## What it answers

For one three-phase, single-speed motor on its own branch, squirrel cage or wound rotor, 600 volts and under, continuous duty, started across the line: the full-load current from the motor table, the smallest branch wire, the biggest inverse-time breaker, dual-element fuse, and non time delay fuse, the instantaneous-trip setting, the most the overload may trip at (for overloads in the line leads of a full-voltage starter), and the smallest disconnect ampere rating. It checks a breaker, fuse, or wire they already have: PASS, MARGINAL, or FAIL. The worksheet says which current set each answer and why.

Its rules are written in `contracts/motor-circuit.md`. That page is the whole agreement.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what the motor is. Take it the way they say it: "25 horse, 460, three-phase." Check it is one single-speed motor, continuous duty, started across the line. A hoist or crane, a motor on a drive (VFD), a wye-delta or part-winding starter, or an air conditioner or chiller compressor is not this tool.
2. Ask only for what's missing, one or two things at a time:
   - Horsepower (`hp`) off the nameplate. It takes 25, 7.5, "7-1/2", "1/2", or "25 hp". A slash like "10/5" is a two-speed plate and is refused. It has to be a row of the table at their voltage. 250 horse and up is only at 460 and 575 volts.
   - Volts line to line (`volts`). 200, 208, 220 to 240, 440 to 480, or 550 to 600. Anything else is refused. 120, 127, 277, and 347 are line to neutral and are refused by name.
   - Phase (`phase`). It has to be three.
   - Kind of motor (`motor_type`): squirrel cage (also "induction" or "standard"), energy efficient or premium efficiency, or wound rotor ("slip ring" is wound rotor). Synchronous and DC are refused. A drive word in the type (VFD, inverter, variable speed) is refused: the wire to a drive is sized from the drive's input current. Any speed in the type ("two speed", "3-speed", "2spd", "1800/900 rpm") or a multispeed winding word (Dahlander, pole changing, consequent pole, PAM) is refused: a motor with more than one speed is not covered. "Single speed" or "constant speed" is fine. Voltages and horsepower go in their own inputs, not the type. "Energy efficient" or "premium" puts it in the energy efficient class; "standard efficiency" or "high efficiency" is plain squirrel cage. On an energy efficient or premium motor, the 1100 percent instantaneous-trip figure is used only when the motor is design B, from the design letter or "design B" in the type words. A letter said in the type words after "design" counts everywhere a design letter does, including the wire column. "C face" is a mounting, not a design letter. Without a letter it uses the squirrel cage row and asks for the letter.
   - Nameplate full-load amps (`nameplate_fla`), in amps, for the voltage they are running. A must-have. One figure: "6/3" off a dual-voltage plate is refused. A nameplate that takes in less power than the hp puts out (hp x 746 over 1.732 x volts x amps) is refused, and the message asks them to read the volts and amps pair back off the plate.
   - Is it a slow motor, under 1,200 rpm, or a high-torque motor (`low_speed_or_high_torque`)? Yes or no. If they don't know, leave it out: the breaker then comes from the smaller of the table and the nameplate. A breaker or fuse they give is then judged both ways. If the two answers differ it comes back MARGINAL with this question first and what each answer gives; ask it.
   - Full-load rpm off the nameplate (`rpm`, 200 to 3,600), if it shows. Under 1,200 makes it a slow motor whatever they said.
   - Is it multispeed (`multispeed`)? Yes is refused: each winding has its own current, overload, and breaker limit.
   - Service factor (`service_factor`, 1.0 to 1.5, written like 1.15). 1.15 or more puts the overload at 125 percent, else 115. 115 for a service factor is refused; it wants 1.15.
   - Temperature rise (`temperature_rise_c`): ask for the figure next to the word RISE on the plate, never the one next to AMB, which is the ambient. 40 C or less also puts the overload at 125 percent.
   - Copper or aluminum (`material`)? They have to say it.
   - Is every lug the wire lands on marked 75 C: breaker or fused switch, starter, and disconnect (`terminals_marked_75c`: yes, no, 60, 75, or "60/75")? Does any lug say 60 C only (`terminals_marked_60c_only`)? What design letter is on the nameplate (`design_letter`: A, B, C, or D)? That's the design letter, not the code letter. Leave it off a wound rotor motor; it is refused there, and a wound rotor at 100 amps or under is sized at 60 C anyway.
   - A breaker they already have (`breaker_amps`), a fuse (`fuse_amps` and `fuse_type`: dual element, time delay, non time delay, or Class CC, which stops at 30 amps), or a wire (`conductor_size`, and `conductor_sets` if it runs parallel). A fuse size with no kind is refused. Sets with no size is refused.
   - Any number but horsepower with a slash in it is refused. Ask for the one figure.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "25 horse, 460 volt three-phase, squirrel cage, nameplate 32 amps, service factor 1.15, not slow or high-torque, design B, lugs marked 75, copper. That what you have?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate motor-circuit --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools motor-circuit` includes a sample input in `example`.
5. Give the answer first, in one line. If a check failed, lead with that. "Number 8 copper. Breaker 90 amps max, or a 60 amp dual-element fuse. The overload must trip at or under 40 amps." Never tell them to set the overload to that figure. Say what the answer says: set an adjustable relay, or pick heaters, by the nameplate amps and the maker's instructions. Dialing a relay to this figure sets it too high.
6. Show the picture (`sheet.svg` in the new result folder). Breaker, wire, overload, motor, each with its number.
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The worksheet names each table it used. The motor table and the ampacity table are NEC tables checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet gives the date. If it prints "TABLE VALUES NOT YET CHECKED," name those tables plainly: they are not checked against a printed code, and they should check them against their own book.
9. Say every warning the calculator returned. Do not drop one.
10. Offer the next move: "Want it at 208? Want the voltage drop on that run? Want the wire derated for heat or a full pipe?"

If the calculator refuses, tell them what it said and ask them the question it names. Do not change a number to get it through, and do not tell them what number would. There is no input that lets a refused number through.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. A motor pulls six or eight times its running current when it starts. The breaker in front of it is there for a short or a ground fault, not for overload. So it's allowed to be big, up to 250 percent for a breaker, so the motor can start. The overload in the starter is what keeps the motor from running hot. The figure here is the most it may trip at, 125 or 115 percent of the nameplate, rounded down. The relay itself is set by the nameplate amps and the maker's instructions, because most relays add their own margin on top.

There are three currents, and each one leans a different way. The wire and disconnect answers come from the larger of the table and the nameplate, because bigger wire never hurts. The code minimum is the table current on an ordinary motor and the nameplate on a slow or high-torque one. A wire they have that meets the code minimum but not the larger is MARGINAL with both figures, never a FAIL. When they did not say if it is slow or high-torque, a wire that meets one and not the other comes back MARGINAL with that question first, and the disconnect shows the code minimum and the larger as the better job. The breaker comes from the table on an ordinary motor and from the nameplate on a slow or high-torque motor, because those really pull more. When they don't say which, it takes the smaller, because a bigger number lets a bigger breaker in. The overload comes from the nameplate alone, because it protects that one motor.

A breaker under the motor's nameplate amps fails: it won't carry the motor. If the motor won't start on the maximum, the rule lets you go up to a ceiling: 225 percent for a dual-element fuse of 600 amps or less, 400 for a non time delay fuse of 600 amps or less, 300 for any fuse from 601 to 6000 amps, and 400 or 300 for a breaker (430.52(C)(1)(b) in 2023, 430.52(C)(1) Exception No. 2 in 2017). A time-delay Class CC fuse is judged as a non time delay fuse: 300 percent, ceiling 400. A fuse they call just "time delay", 30 amps or under, that is over the dual-element ceiling but within the Class CC one is MARGINAL: read the class off the fuse. That shows as MARGINAL, never a clean pass. Over the ceiling is a fail. The starter's own label can hold the breaker lower, and the worksheet says to read it.

The wire is held to the coolest end it lands on. The circuit counts as 100 amps or under when the wire amps are, or when their breaker or fuse is. There it's 60 C unless every lug is marked 75 C or the motor has design letter B, C, or D; either one is enough. #1 and smaller wire takes the same rule on any circuit, because a terminal made for #14 through #1 is 60 C (110.14(C)(1)(a)). Over 100 amps on 1/0 and up it's 75 C unless a lug says 60 C only. The wire size is the table ampacity at 30 C with three or fewer wires in the pipe. Heat or a full pipe is a separate check: run wire-derating.

A number 14 can sit on a 30 amp breaker on a motor. The small-wire limits do not apply on a motor branch: the overload covers overload, and the breaker only has to clear a short. The worksheet says what the rule allows when it happens.

Then show them the code: open `src/ohmni_calc/calc_motor_circuit.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess horsepower, voltage, the motor type, the wire material, or the nameplate amps.
- It does not do single-phase, DC, synchronous, or any motor with more than one speed.
- It is not for a hermetic refrigerant compressor, like an air conditioner or a chiller. Run hvac-equipment: it sizes from the nameplate MCA and MOCP, or from the rated-load current and branch-circuit selection current.
- It is not for a motor fed from an electronic drive (VFD, inverter, variable speed). It refuses it. Any "drive" in the motor type is refused unless it is plainly mechanical: a belt, v-belt, direct, chain, or gear drive, or the drive end, side, shaft, belt, pulley, or sheave, runs. An inverter duty motor runs when they say it is started across the line; otherwise ask them whether it is on a drive. The wire to a drive is sized from the drive's input current.
- It is not for a motor in other than continuous duty, like a hoist or a crane. Those take a different percent for the wire.
- It is not for a wye-delta or part-winding starter. There the overloads sit in the winding leads and are set lower.
- It does not do more than one motor on a feeder (run motor-feeder), or the control circuit.
- It does not take a wire column (`temp`), a nameplate override, poles, or frequency. Those were taken out on purpose.
- It does not derate the wire for heat or bundling, or size the raceways or the grounds for parallel sets.
- It will not say the installation passes inspection.

## Tables it uses

The motor full-load current table (believed to match Table 430.250), the ampacity table (believed to match Table 310.16 in 2023, Table 310.15(B)(16) in 2017), standard breaker ratings and the fuse-only ratings (believed to match 240.6(A)), in `src/ohmni_calc/tables.py`, the terminal rule (believed to match 110.14(C)(1)), plus the motor percentages: 125 for the wire, 125 or 115 for the overload, 115 for the disconnect (believed to match 430.22, 430.32(A)(1), and 430.110), the short-circuit device percents by motor type (believed to match Table 430.52(C)(1) in 2023, Table 430.52 in 2017), the starting ceilings (believed to match 430.52(C)(1)(b) in 2023, 430.52(C)(1) Exception No. 2 in 2017), and the smallest wire allowed in parallel (believed to match 310.10(G) in 2023, 310.10(H) in 2017), added by the calculator. All were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the worksheet gives the date. On a Chicago run the worksheet says Chicago adopts the sections this calculation uses without change.
