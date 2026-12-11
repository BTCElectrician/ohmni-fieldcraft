# Input Contract: motor-circuit

This is the whole agreement for the motor calculator: every input it takes, what each one has to agree with, which current sets which answer, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused.

Code sections are named as "believed to match". The NEC tables the calculator reads have been checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet names each one with the date it was checked.

## What it covers, and what it refuses

It covers one three-phase, single-speed motor on its own branch circuit, squirrel cage or wound rotor, 600 V and under, continuous duty, started across the line.

It refuses, by name and with a plain reason:

- A single-phase or DC motor.
- A synchronous motor. Its full-load current comes from its own table column and its power factor, and this calculator does not carry them.
- A multispeed motor. Each winding has its own current, its own overload, and a breaker held to the smallest winding, and this calculator takes one current. It is refused these ways:
  - A slash in the type that is a voltage pair or a horsepower ("squirrel cage 230/460 V", "3/4 hp squirrel cage", "208-230/460") is refused with its own message: "Leave voltages and horsepower out of the motor type; give them in their own inputs."
  - A multispeed winding named in `motor_type`: "Dahlander", "pole changing", "consequent pole", "pole amplitude", "PAM", "two winding", "2 winding". These give the multispeed reason.
  - `multispeed` yes, and an `hp` written as a fraction whose top is as large as its bottom or larger ("10/5", "4/2"), which reads as a two-speed nameplate. Both give the multispeed reason.
  - A `motor_type` that contains "speed", "speeds", or "spd" in any form ("three speed", "3-speed", "2spd", "twospeed", "high/low speed"), or two numbers joined by a slash ("1800/900 rpm"). Words that say it has one speed ("single speed", "single-speed", "one speed", "1 speed", "constant speed") are let through: they say what this calculator covers. An rpm pair ("1800/900 rpm", or a bare pair that is not a voltage pair or a fraction) is a speed. The message is: "The motor type names a speed. A motor with more than one speed is not covered: each winding has its own current, its own overload, and a breaker held to the smallest winding. If this is a single-speed motor, leave the speed out of the type and give the rpm."
- A horsepower that is not a row of the table at that voltage.
- A motor fed from an electronic drive, named in `motor_type`: "VFD", "VSD", "ASD", "AFD", "inverter", "variable frequency", "variable speed", "adjustable speed", "adjustable frequency", "on a drive", "drive fed", "fed by a drive", "fed from a drive", "frequency drive". The message says the wire to a drive is sized from the drive's rated input current (believed to match 430.122(A)) and is not worked here. Any other "drive" ("electronic drive", "AC drive", a bare "drive") is refused the same way, unless it is plainly mechanical: "belt drive", "v-belt drive", "direct drive", "chain drive", "gear drive", "drive end", "drive side", "drive shaft", "drive belt", "drive pulley", "drive sheave" run. "Soft start" is not a drive and runs. "Inverter duty" or "inverter rated" names what the motor can take: with "across the line", "across-the-line", "ATL", "direct on line", "direct-on-line", "DOL", "line start", "line started", "full voltage", "FVNR", "FVR", "contactor", or "starter" in the words it runs; alone it is refused with the question "is it fed from a drive, or started across the line?"
- A nameplate current that cannot run the motor. See "Power in against power out".

It says on every worksheet that it is not for:

- A hermetic refrigerant compressor, such as an air conditioner or a chiller. Those are sized from the nameplate rated-load current and branch-circuit selection current: the worksheet says to run hvac-equipment.
- A motor fed from a drive. The wire to a drive is sized from the drive's input current.
- More than one motor on a feeder (the worksheet says to run motor-feeder), and the control circuit.
- A motor in other than continuous duty, such as a hoist or a crane. Those take a different percent for the wire.
- A wye-delta or part-winding starter. There the overloads sit in the winding leads and are set lower than the figure here.

Notes and comments in the input, and any name that starts with an underscore, are refused. This is a contract calculator, and the shared reader refuses them for every contract calculator: a fact parked in a note is a fact the answer never saw.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `hp` | Nameplate horsepower | Yes | A table row. Reads `7.5`, `7-1/2`, `1/2`, `3/4`, `1-1/2`, `"25 hp"`. A fraction whose top is as large as its bottom or larger, like "10/5", is refused as a two-speed plate | Has to be a row of the table at this voltage. 250 hp and up only at 460 V and 575 V |
| `volts` | Line-to-line volts | Yes | Number. `core.line_to_line` refuses 120, 127, 277, 347 | Picks the table column: 200; 208; 220 to 240 reads 230; 440 to 480 reads 460; 550 to 600 reads 575. Anything else is refused |
| `phase` | 3 | Yes | `core.phase_of`. 1 is refused | |
| `motor_type` | Kind of motor | Yes | "squirrel cage", "induction", "standard"; "design B energy efficient", "premium efficiency", "energy efficient"; "wound rotor", also "slip ring", "slip-ring", "slipring", "woundrotor", "wound-rotor". "Standard efficiency", "high efficiency", and "efficiency 93" are squirrel cage. "synchronous", "DC", drive words, multispeed winding words, and speed words are refused | Picks the row of the short-circuit percent table. See "Energy efficient and premium efficiency" |
| `nameplate_fla` | Full-load amps off the nameplate, at the voltage they are running | Yes | Number, amps | Against the table current: see "Nameplate against the table" |
| `low_speed_or_high_torque` | Is it a slow motor (under 1,200 rpm) or a high-torque motor | No | `core.yes_no` | See "Which current sets what" |
| `multispeed` | Is it a multispeed motor | No | `core.yes_no`. Yes is refused, with the reason | |
| `rpm` | Full-load rpm off the nameplate | No | Number, 200 to 3,600 | Under 1,200 makes it a low-speed motor whatever the yes or no above says |
| `service_factor` | Service factor off the nameplate | No | 1.0 to 1.5. "115" is refused with "give 1.15" | Sets the overload percent |
| `temperature_rise_c` | Temperature rise marked on the nameplate, the figure next to RISE, not the one next to AMB | No | Number, 20 to 140. Outside that is refused with "read the figure next to RISE" | 40 C or less sets the overload at 125 percent, the same as a service factor of 1.15 or more (added 2026-11-20 from the table check) |
| `material` | Wire metal | Yes | `tables.mat` | |
| `terminals_marked_75c` | Is every lug this wire lands on marked 75 C: the breaker or fused switch, the starter, and the disconnect | No | `terminal_marking` from `calc_continuous_load.py`: yes, no, 60, 75, and "60/75", which reads as yes | Sets the wire column. See "The wire column" |
| `terminals_marked_60c_only` | A lug says 60 C only | No | `core.yes_no` | Forces 60 C. With `terminals_marked_75c` yes it is a contradiction and is refused |
| `design_letter` | Design letter off the nameplate | No | A, B, C, or D | B, C, or D allows the 75 C column on its own (110.14(C)(1)(a)(4)), as the marking does. With an energy efficient or premium motor it also picks the short-circuit row. A letter that differs from a letter named in the `motor_type` words is refused: one of the two was misread. A design letter on a wound rotor motor is refused: the letters are for squirrel cage motors, and a B there is likely the insulation class |
| `conductor_size`, `conductor_sets` | The wire they have, and how many sets | No. Sets needs a size. Sets is 1 when not given, said as a step | Size normalized by `core.run`. Sets 1 to 12 | Checked against the wire the load needs. Parallel is 1/0 and larger |
| `breaker_amps` | The inverse-time breaker they have | No | Number, 1 to 6000 | Checked against the maximum |
| `fuse_amps`, `fuse_type` | The fuse they have, and its kind | No. `fuse_amps` needs `fuse_type`. A `fuse_type` with no `fuse_amps` is read and a step says there was nothing to check | `fuse_type` is "dual element" (also "time delay"), "non time delay", or Class CC (any words with "cc": "time delay Class CC", "cc time delay", "class CC"). A Class CC fuse over 30 A does not exist and is refused: read the class and the amps off the fuse again | Checked against the maximum for that kind |

**Every number except `hp` refuses a slash.** "6/3" for the amps is a dual-voltage plate and "8/4" for anything is two speeds. The message says so and asks for the one figure. `hp` takes a slash only as a fraction under one, alone or after a whole number.

## Energy efficient and premium efficiency

Table 430.52(C)(1) (Table 430.52 in 2017) has a row for "Design B energy-efficient and Design B premium efficiency". Its 1100 percent instantaneous-trip figure belongs only to a motor known to be design B. The other percents in that row are the same as the squirrel cage row.

The energy efficient class needs the words "energy efficient" (with or without a hyphen) or "premium". "Efficiency" alone, as in "standard efficiency", "high efficiency", or "efficiency 93", is the squirrel cage row, 800 percent.

A design letter is taken from the type words only when the word "design" comes right before it: "design B", "design-B", "NEMA design B". "C face" and "C-face" are a mounting, not a design letter.

- "premium efficiency", "energy efficient", or "design B energy efficient", with `design_letter` B or the letter B in the type words: the design B energy efficient row, 1100 percent.
- The same words with design letter A, C, or D, from either place: the squirrel cage row, 800 percent. A step says the 1100 figure is for design B.
- The same words with no design letter: the squirrel cage row, 800 percent. A step says "1100 percent is for a motor marked design B. Give the design letter." The lower setting is the safe side for a breaker.
- A letter in the type words and a different `design_letter`: refused, with both letters named.

A letter read from the type words after "design" acts everywhere a typed `design_letter` acts: the short-circuit row and the wire column (believed to match 110.14(C)(1)(a)(4)). "NEMA design B squirrel cage" with every lug marked 75 C sizes at 75 C.

**Taken out, on purpose:** `temp`, `nameplate_fla_confirmed`, `temp_rise_c` (the rise now comes in as `temperature_rise_c`, asked the way the service factor is), `poles`, `hz`, and the old `low_speed_high_torque_or_multispeed`. The wire column comes only from the marking and the design letter. No input lets a number through after it was refused.

## Which current sets what

There are three currents and the safe side is different for each.

| Answer | Current it comes from | Why that is the safe side |
| --- | --- | --- |
| Wire | The answer: the larger of table and nameplate, times 125 percent. The code minimum: the table on an ordinary motor, the nameplate on a low-speed or high-torque motor (believed to match 430.6(A)(1) and 430.22) | Bigger wire is never the unsafe way. A wire they give that meets the code minimum and not the larger is MARGINAL, never FAIL. Kind not said: judged both ways, like the devices. It carries one and not the other: MARGINAL, with the question first and what each answer gives. FAIL only when it fails both ways |
| Disconnect | The same two currents, times 115 percent, and horsepower rated (believed to match 430.110). When the code minimum is lower, the answer gives both: the code minimum, and the larger as the better job | Same |
| Breaker and fuse maximum | Ordinary motor: the table. Low-speed or high-torque: the nameplate (believed to match 430.6(A)(1)). **Not said either way: the smaller of the two** | A larger current allows a larger breaker, so the smaller is the safe side when the kind is not known |
| Overload | The nameplate alone (believed to match 430.6(A)(2) and 430.32) | It protects that motor |

"Low-speed" is decided by `rpm` when given (under 1,200), or by the yes or no. If the rpm says slow and they said no, the rpm wins and a warning says so.

The step for the breaker current says which of the three cases applied.


**Not said, and the two currents give different maximums.** "Not said" means `low_speed_or_high_torque` was not given and no `rpm` under 1,200 was given. When the breaker or either fuse maximum figured from the table differs from the one figured from the nameplate, a warning names the larger current and the answer that would bring it in: "no" brings in the table, "yes" brings in the nameplate. With no rpm it says "If it is neither" or "If it is one of those". With an rpm of 1,200 or more given it says "If it is not high torque" or "If it is high torque".

**A device they give, when the kind is not said, is judged both ways**: from the table current and from the nameplate current, each with its own maximum and its own ceiling. If the two verdicts are the same, that is the verdict, worded from the smaller current. A device that fails both ways still fails. If they differ, it is MARGINAL. Its first words name the question, and then it says what each answer gives:
- "Say whether the motor is under 1,200 rpm or high torque. If it is neither, the table current sets the maximum at 90 A and the ceiling at 136 A, and this 125 A inverse-time breaker is MARGINAL, over the maximum and within the ceiling. If it is one of those, the nameplate current sets the maximum at 80 A and the ceiling at 118 A, and this 125 A inverse-time breaker is FAIL, over the ceiling."
- When an rpm of 1,200 or more was given, only the high-torque question is left: "Say whether the motor is high torque. If it is not, ... If it is, ...". No "one of those" and no "neither", in the check or the warning.
- The floor is the nameplate current both ways, so a device under it fails both ways and a device at or over it is judged on the maximum and the ceiling alone.
- The "will not start" sentence is printed only when both verdicts are MARGINAL.

## Power in against power out

A motor cannot put out more than it takes in. When hp x 746 is more than 1.732 x volts x nameplate amps, it is refused, and the message gives both figures and asks them to read back the volts and amps pair off the nameplate; a dual-voltage plate has two. This comes before the window below. On most motors it is the tighter floor: 25 hp at 460 V needs at least 23.4 A, which is 0.69 times the 34 A table. On a small motor the 0.5 window is tighter.

## Nameplate against the table

- Nameplate from 0.5 to 1.3 times the table current runs.
- With low-speed or high-torque yes, or an rpm under 1,200: 0.5 to 1.5 times runs, with a warning over 1.3.
- Outside that it is refused. The message gives both numbers and names the usual slip: the 230 V amps read off a 230/460 plate, which comes out near twice the table. It asks them to read the amps for the voltage they are running.
- Over 1.3 and up to 1.5 times, when neither `low_speed_or_high_torque` nor `rpm` was given, the refusal adds: "If this is a slow motor, give the rpm off the nameplate." Over 1.5 times, or when they said the motor is slow, it does not say what answer would get the job through.

There is no flag that lifts this. 1.5 is the limit because the dual-voltage slip lands between 1.7 and 2.0, and a real slow motor runs well under that.

## The wire column

Believed to match 110.14(C)(1). The wire is held to the coolest end it lands on.

- The circuit is "100 A or under" when the required wire amps are 100 A or under, or when the breaker or fuse they gave is 100 A or under. Either one makes it so.
- Over 100 A on 1/0 and larger: 75 C, unless a lug is marked 60 C only.
- 100 A or under, and #1 and smaller on a circuit of any rating: 75 C when `terminals_marked_75c` is yes (equipment listed and identified for 75 C conductors, 110.14(C)(1)(a)(3), any motor), **or** when the design letter is B, C, or D (110.14(C)(1)(a)(4), 75 C wire at its 75 C ampacity). Either one is enough; the two are independent (table check round two, 2026-11-20: requiring both failed a design A motor with 75 C lugs on #8 for 42.5 A). Otherwise 60 C. 110.14(C)(1)(a) covers circuits of 100 A or less OR terminals marked for #14 through #1, so a #1 or smaller wire on a circuit over 100 A asks the same question (table check, 2026-11-20). Each size is read in its own column, so the wire picked can be 1/0 at 75 C because #1 at 60 C was short.
- A wound rotor motor has no design letter, so at 100 A or under, or on #1 and smaller, only the lug marking allows 75 C. With the lugs not marked a step says: "A wound rotor motor at 100 A or under, or on #1 and smaller wire, is sized at 60 C unless every lug is marked 75 C." No warning ever asks a wound rotor motor for a design letter; with the marking not given, a warning names the wire marked lugs would allow.
- On a squirrel cage motor at 60 C, when the marking or the letter was not said and either would allow a smaller wire, a warning names what could clear it (either one is enough) and that wire. Nothing is printed when 75 C gives the same wire, or when nothing unsaid could clear it (lugs said not marked and design A).
- The 75 C allowance for design B, C, or D (110.14(C)(1)(a)(4)) is read here only. No other calculator takes a design letter.
- The wire answer and every wire check say the basis in words: table ampacity at 30 C with three or fewer current-carrying wires, before any correction for heat or bundling, and point to wire-derating.

"Required wire amps" is 125 percent of the larger of table and nameplate.

Wire is the smallest size whose ampacity in that column is at least the required amps. One set up to 600 kcmil, then the fewest equal parallel sets of 1/0 and larger. The small-wire breaker limits do not apply to a motor branch circuit (believed to match 240.4(G)); a step says so when the wire is #14 through #10.

## The short-circuit device

Percent of the breaker current, by motor type (believed to match Table 430.52(C)(1) in 2023, Table 430.52 in 2017). The design B energy efficient row is used only for a motor known to be design B (see "Energy efficient and premium efficiency"):

| Motor type | Non-time-delay fuse | Dual-element fuse | Instantaneous-trip breaker | Inverse-time breaker |
| --- | --- | --- | --- | --- |
| Squirrel cage | 300 | 175 | 800 | 250 |
| Design B energy efficient | 300 | 175 | 1100 | 250 |
| Wound rotor | 150 | 150 | 800 | 150 |

A time-delay Class CC fuse is judged in the non-time-delay column, 300 percent with the usual next standard size, and its ceiling is 400 percent (believed to match the note to Table 430.52(C)(1) and 430.52(C)(1)(b)). A fuse they call "time delay" with no class, 30 A or under, that is over the dual-element ceiling and within the Class CC ceiling, is MARGINAL: "If this is a Class CC fuse it is within its ceiling; read the class off the fuse." A fuse they call "dual element" is judged as one.

The maximum is that percent of the current, and when it is not a standard rating, the next standard rating up (believed to match 430.52(C)(1)(a) in 2023, 430.52(C)(1) Exception No. 1 in 2017). Fuses count the fuse-only ratings. The instantaneous-trip figure is a setting, with no next size up.

When they give a device:

- Under the nameplate current: FAIL, "It will not carry the motor." The floor is the motor's own amps in every case, whichever current set the maximum. A device too small is a nuisance, not a hazard, so this is not the unsafe side.
- From the nameplate current up to the maximum: PASS, with a step that the starter's own marked maximum governs when it is lower (believed to match 430.52(C)(2)).
- Over the maximum and at or under the starting ceiling: MARGINAL. The detail says it is allowed only where the motor will not start on the maximum (believed to match 430.52(C)(1)(b) in 2023, Exception No. 2 in 2017). The "not said" case above comes first.
- Ceilings, as a percent of the same current, from the 2017 text of 430.52(C)(1) Exception No. 2 (read on the printed page, 2026-11-20; the same percents are 430.52(C)(1)(b) in the printed 2023 NEC, read 2026-12-10): (a) a non-time-delay fuse of 600 A or less, or a time-delay Class CC, 400 percent; (b) a time-delay (dual-element) fuse 225 percent; (c) an inverse-time breaker 400 when the motor's full-load current is 100 A or less, 300 when it is over; (d) a fuse in the 601 to 6,000 A class, of either kind, 300 percent.
  - Dual-element fuse 600 A or less: 225 percent. Over 600 A: 300 percent.
  - Non-time-delay fuse 600 A or less: 400 percent. Over 600 A: 300 percent, the same as its maximum before rounding, so there is no marginal band: the next standard size up is the most it can be.
- Over the ceiling: FAIL. The detail names the maximum first: "Over the 15 A maximum, and over the 4.4 A ceiling for a device larger than the maximum."

## The overload

Percent of nameplate amps (believed to match 430.32(A)(1)):

- 125 when the service factor is 1.15 or more.
- 125 when the marked temperature rise is 40 C or less (`temperature_rise_c`).
- 115 otherwise, including when neither was given. That is the smaller figure, and a step says why.

The rise is the figure next to RISE on the plate. The "40 C" next to AMB on most nameplates is the ambient, and reading it as the rise sets the overload too high, so the question names the word to read. The percent is taken on the nameplate amps, not the table current.

Every overload answer says it is for overloads in the line leads of a full-voltage starter.

The overload figure is rounded down, never up. Every shown minimum (wire amps needed, disconnect amps) is rounded up, never shown below itself.

The figure is the most the overload may trip at, never a dial setting. The code text (430.32(A)(1)) says the device is selected to trip at no more than that percent. The step and the answer read "overload: must trip at or under 40.0 A (125% of 32 A nameplate)", followed by: "Set an adjustable relay, or pick heaters, by the nameplate amps and the maker's instructions. Dialing a relay to this figure sets it too high." The picture tag reads "Overload trips at or under 40.0 A".

## What the answer and the picture show

- The answer leads with any failed check. No pass is shown while a check failed.
- Every default is a step. Every current names where it came from.
- No statement that anything is safe, legal, right, or passes inspection. A step says what a rule allows, never that the job is right.

## Hand cases the calculator has to hit

Table currents used: at 460 V, 1/2 hp 1.1 A, 7-1/2 hp 11 A, 10 hp 14 A, 25 hp 34 A, 50 hp 65 A, 75 hp 96 A, 250 hp 302 A. Copper ampacity at 60 C and 75 C: #14 15 and 20; #12 20 and 25; #10 30 and 35; #8 40 and 50; #6 55 and 65; #4 70 and 85; #3 85 and 100; #2 95 and 115; #1 110 and 130; 500 kcmil 320 and 380.

All are 460 V, three-phase, squirrel cage, copper, unless said.

| # | Job | Answer |
| --- | --- | --- |
| 1 | 25 hp, nameplate 32, SF 1.15, low-speed or high-torque no, design B, lugs marked 75 yes | Wire 34 x 1.25 = 42.5 A, 75 C, #8 (50 A). Breaker 34 x 2.5 = 85, so 90 A. Dual-element 59.5, so 60 A. Non-time-delay 102, so 110 A. Instantaneous 272 A. Overload must trip at or under 32 x 1.25 = 40.0 A, set by the nameplate amps. Disconnect 34 x 1.15 = 39.1 A |
| 2 | Same, lugs not said | Design B allows 75 C on its own: #8 (50 A), no warning. With the letter also not said: 60 C, #6 (55 A), and a warning names #8 at 75 C with either the marking or a B, C, or D letter |
| 3 | Same as 1, but low-speed not said | Breaker from the smaller, 32: 32 x 2.5 = 80, so 80 A. Dual-element 56, so 60 A. Wire still from 34. From 34 the breaker would be 90 A, so the warning names the 34 A table. With `breaker_amps` 90: from 34 it is within the 90 A maximum, from 32 it is over 80 and under the 128 A ceiling, so MARGINAL with the question. With 100: MARGINAL both ways (ceilings 136 and 128), so MARGINAL, will not start |
| 4 | 10 hp, nameplate 18, SF 1.15, low-speed not said | Breaker from 14: 35 A. Dual-element 24.5, so 25 A. Non-time-delay 42, so 45 A. Wire from 18: 22.5 A, 60 C, #10. Overload must trip at or under 22.5 A. From 18 the breaker would be 45 A, so the warning names the 18 A nameplate. With `breaker_amps` 45: MARGINAL, the question first, "If it is one of those, the nameplate current sets the maximum at 45 A" |
| 5 | 10 hp, nameplate 18, low-speed yes | Breaker from 18: 45 A. Dual-element 31.5, so 35 A. Non-time-delay 54, so 60 A |
| 6 | 50 hp, `rpm` 880, nameplate 60 | Slow by the rpm. Breaker from 60: 150 A. Wire from 65: 81.25 A, 60 C, #3 (85 A) |
| 7 | Case 1 with `breaker_amps` 125 | Maximum 90. Ceiling 34 x 4 = 136. 125 is MARGINAL |
| 8 | Case 1 with `breaker_amps` 150 | Over 136. FAIL |
| 9 | Case 1 with `fuse_amps` 60 and no `fuse_type` | Refused: asks the fuse kind |
| 10 | 25 hp wound rotor, nameplate 32, ordinary | 34 x 1.5 = 51, so 60 A breaker, 60 A either fuse |
| 11 | 25 hp synchronous | Refused |
| 12 | 25 hp, nameplate 64, low-speed not said | Refused: 1.88 times the table |
| 13 | 25 hp, nameplate 48, SF 1.15, low-speed or high-torque yes | 1.41 times: runs with a warning. Breaker from 48: 120, so 125 A. Overload 48 x 1.25 = 60.0 A |
| 14 | 25 hp, nameplate 62, low-speed or high-torque yes, or `rpm` 880 | Refused: 1.82 times the table. This is the 62/31 dual-voltage plate read at the wrong voltage |
| 15 | Case 1 with no service factor | Overload 32 x 1.15 = 36.8 A, and a step says why |
| 16 | 250 hp, nameplate 290, ordinary, SF 1.15 | Wire 377.5 A, 75 C, 500 kcmil (380 A). Breaker 755, so 800 A. Dual-element 528.5, so 600 A. Disconnect 347.3 A |
| 17 | 75 hp, nameplate 92, ordinary, lugs not said | Wire 120 A. #1 at 60 C is 110 A, short (terminals for #14 through #1); 1/0 at 75 C, 150 A. A warning names #1 at 75 C with the lugs marked or design B, C, or D |
| 18 | Case 1 with `conductor_size` 1 and `conductor_sets` 2 | FAIL: parallel is 1/0 and larger |
| 19 | `volts` 277 | Refused as line to neutral. `volts` 400 is refused: no column |
| 20 | `hp` 12 | Refused: lists the rows. `hp` "7-1/2" and "1/2" run |
| 21 | Case 1 with `temp` 75, `nameplate_fla_confirmed` yes, `temp_rise_c` 40, `poles` 4, or `hz` 60 | Each is refused as an input it does not take |
| 22 | Case 1 with `motor_type` premium efficiency and `design_letter` C | Runs on the squirrel cage row: instantaneous 34 x 8 = 272 A, and a step says 1100 is for design B. Wire #8 at 75 C. With `design_letter` B: 34 x 11 = 374 A |
| 23 | Case 1 with `multispeed` yes | Refused, with the reason |
| 24 | 250 hp, nameplate 290, low-speed or high-torque no, non-time-delay `fuse_amps` 1200 | Maximum 302 x 3 = 906, so 1000 A. Ceiling for a non-time-delay fuse over 600 A is 300 percent: 906 A. 1200 is over it: FAIL. 1000 is the next size up and is a PASS |
| 25 | Case 1 with `breaker_amps` 30 | Under the 32 A nameplate: FAIL, it will not carry the motor. 32 A: PASS (it failed while the floor was the 34 A table) |
| 26 | Case 1 with `nameplate_fla` "64/32" | Refused: a dual-voltage plate, give the amps for 460 V |
| 27 | 25 hp wound rotor with `design_letter` B | Refused: design letters are for squirrel cage motors |
| 28 | Case 1 with no `design_letter` and `motor_type` "design A premium efficiency" | Runs on the squirrel cage row: instantaneous 272 A, and a step says 1100 is for design B |
| 29 | 50 hp wound rotor, nameplate 62, low-speed or high-torque no, `breaker_amps` 100, lugs not said | Wire 65 x 1.25 = 81.25 A, and the 100 A breaker also makes it 100 A or under: 60 C, #3 (85 A). Breaker 65 x 1.5 = 97.5, so 100 A: PASS |
| 30 | 60 hp, nameplate 75, low-speed or high-torque no, `terminals_marked_75c` no | Table 77 A. Wire 96.25 A, 100 or under, 60 C: #1 (110 A). The letter was not given, and B, C, or D would allow #3 at 75 C (100 A): the warning names the letter only. With design B: #3 at 75 C |
| 31 | 75 hp, nameplate 92, low-speed or high-torque no, `terminals_marked_75c` no | Wire 120 A, #1 held to 60 C, 1/0 at 75 C (150 A). A warning names #1 at 75 C with a B, C, or D letter. With design A: no warning |
| 32 | Case 1 with `terminals_marked_75c` "60/75" | Reads as marked 75 C: #8 |
| 33 | Case 1 at SF 1.15 with nameplate 11 on a 7-1/2 hp motor | Overload 11 x 1.25 = 13.75, printed as must trip at or under 13.7 A |
| 34 | 25 hp, 480 V, nameplate 29.5, SF 1.15, design B, lugs 75 yes, low-speed not said, `breaker_amps` 90 | From 29.5: 73.75, so 80 A. From 34: 85, so 90 A. From the table 90 is within the maximum; from 29.5 it is over 80 and under 118: MARGINAL, "...If it is neither, the table current sets the maximum at 90 A and the ceiling at 136 A, and this 90 A inverse-time breaker is within the maximum..." Answering no: PASS |
| 35 | 250 hp, nameplate 290, low-speed or high-torque no, dual-element `fuse_amps` 700 | Maximum 302 x 1.75 = 528.5, so 600 A. A fuse in the 601 to 6000 A class: ceiling 302 x 3 = 906 A. 601, 700, 800: MARGINAL. 1000: FAIL |
| 36 | Case 1 with `motor_type` premium efficiency and no `design_letter` | Squirrel cage row: instantaneous 272 A, and a step asks for the design letter. Lugs marked 75 C: wire at 75 C, #8 |
| 37 | 40 hp wound rotor, nameplate 50, low-speed or high-torque no, lugs marked 75 yes | Table 52 A. Wire 52 x 1.25 = 65 A; the marked lugs allow 75 C: #6 (65 A). Breaker 52 x 1.5 = 78, so 80 A. Lugs not said: 60 C, #4 (70 A), the wound rotor step prints, and no warning asks for a letter |
| 38 | 5 hp, nameplate 10.2, low-speed and rpm not said | Table 7.6 A. 10.2 / 7.6 = 1.34: refused, and the message asks for the rpm if it is a slow motor |
| 39 | 1/2 hp, nameplate 1.1, low-speed or high-torque no, `breaker_amps` 20 | Maximum 1.1 x 2.5 = 2.75, so 15 A. Ceiling 1.1 x 4 = 4.4 A. FAIL: "Over the 15 A maximum, and over the 4.4 A ceiling for a device larger than the maximum." Wire #14 at either column: no 75 C line |
| 40 | Case 1 with `motor_type` "two speed squirrel cage", "three speed", "2spd", or "squirrel cage, 1800/900 rpm", or `hp` "10/5" | Refused: the type words with "The motor type names a speed...", the `hp` with the multispeed reason. `hp` "1/2", "3/4", "7-1/2", "1-1/2" run |
| 41 | Case 1 with `motor_type` "standard efficiency" | Squirrel cage row: instantaneous 34 x 8 = 272 A. "energy-efficient" with design B: 34 x 11 = 374 A |
| 42 | 25 hp at 230 V, nameplate 32, kind not said | Table 68 A. 32 / 68 = 0.47, and 1.732 x 230 x 32 = 12,748 W in against 18,650 W out: refused by the power check first, and no rpm line |
| 43 | Case 1 with `motor_type` "squirrel cage NEMA C face" | Runs: C face is a mounting. Breaker 90 A |
| 44 | 25 hp, nameplate 29.5, `rpm` 1750, `breaker_amps` 90 | From 34: within 90 A. From 29.5: over 80, under 118. MARGINAL: "Say whether the motor is high torque. If it is not, ..." |
| 45 | 25 hp, nameplate 29.5, kind not said, `breaker_amps` 125 | Table: maximum 90, ceiling 34 x 4 = 136, MARGINAL. Nameplate: maximum 80, ceiling 29.5 x 4 = 118, FAIL. They differ: MARGINAL with the question. Said no: MARGINAL, will not start. 150 A: FAIL both ways |
| 46 | 25 hp, nameplate 29.5, SF 1.0, kind not said, dual-element `fuse_amps` 30, or `breaker_amps` 30 | Floor 29.5 A. Fuse maximum 29.5 x 1.75 = 51.6, so 60 A: PASS. Breaker maximum 80 A: PASS. Both were MARGINAL while the table current was a floor. 29 A: FAIL |
| 47 | Case 1 with `motor_type` "slip ring induction", no `design_letter`, #6, `breaker_amps` 90 | Wound rotor: 34 x 1.5 = 51, so 60 A. 90 is over 60 and under 34 x 4 = 136: MARGINAL, will not start |
| 48 | Case 1 with `motor_type` "squirrel cage fed by VFD", or "Dahlander squirrel cage" | Refused: the drive message, or the multispeed reason |
| 49 | Case 1 with `nameplate_fla` 17 | 25 x 746 = 18,650 W out, 1.732 x 460 x 17 = 13,544 W in: refused. 23.5 A (18,723 W in) runs |
| 50 | Case 1 at 10 hp, nameplate 17, `conductor_size` 14, `breaker_amps` 35 | Code 14 x 1.25 = 17.5 A; #14 Cu 75 C carries 20 A. Larger 17 x 1.25 = 21.25 A. MARGINAL, #12 is the better job. Disconnect: 14 x 1.15 = 16.1 A by the code, 17 x 1.15 = 19.55, shown 19.6 A, the better job |
| 51 | Case 1 with `motor_type` "NEMA design B squirrel cage", no `design_letter`, #8 | 75 C: #8 carries 50 A against 42.5 A: PASS |
| 52 | 5 hp, nameplate 7.2, said ordinary, `fuse_amps` 25 | "time delay Class CC": 7.6 x 3 = 22.8, so 25 A: PASS. "time delay": over the 7.6 x 2.25 = 17.1 A dual-element ceiling, within 7.6 x 4 = 30.4 A: MARGINAL, read the class. "dual element": FAIL |
| 53 | 5 hp, nameplate 7.6, said ordinary | Disconnect 7.6 x 1.15 = 8.74, shown 8.8 A |
| 54 | Case 1 at 10 hp, nameplate 17, `conductor_size` 14, `breaker_amps` 35, low-speed not said | Table 14 x 1.25 = 17.5 A, nameplate 17 x 1.25 = 21.25 A. #14 Cu 75 C carries 20 A: one way and not the other. MARGINAL, "Say whether the motor is under 1,200 rpm or high torque..." At 15 hp, nameplate 22 (26.25 and 27.5 A): FAIL both ways |
| 55 | Case 1 with `motor_type` "squirrel cage belt drive" or "direct drive" | Runs: 90 A PASS, #8 PASS. "squirrel cage drive", "fed by an electronic drive", "AC drive", "on a drive": refused. "inverter duty squirrel cage, across the line": runs; "inverter duty squirrel cage" alone: refused with the question |
| 56 | Case 1 with `fuse_type` "class CC", `fuse_amps` 60, no breaker | Refused: Class CC stops at 30 A |

## Review record

- Built to this contract, then reviewed once by an independent reviewer who checked the contract against the code text and the calculator against the contract. The review found nine places the first contract was wrong or loose, three places the calculator differed from it, and three other findings. Each was worked, and the reviewer's saved inputs were rerun.
- The reviewer's verdict before the fixes: yes for ordinary single-speed motors once the nameplate window, multispeed, wye-delta, and the large-fuse ceiling were fixed. Those four were worked. The second read below found that multispeed was closed only for the `multispeed` input, and that the large-fuse ceiling was wrong for a dual-element fuse.
- Open, known, and said on the worksheet: no heat or bundling correction on the wire, one motor only, continuous duty only.

**Second read, 2026-11-19.** An independent reader replayed the first review's inputs and ran 12 ordinary jobs, which all matched by hand. Nine findings, each ruled on:

1. The overload figure read as a dial setting. Fixed: it now reads "must trip at or under", with a sentence to set the relay by the nameplate amps and the maker's instructions. Picture tag and skill changed to match.
2. Two-speed words in `motor_type` ran as a single-speed motor. Fixed: ten speed phrases are refused with the multispeed reason, and an `hp` fraction like "10/5" is refused.
3. Kind not said, nameplate under the table: a MARGINAL with no way out. Fixed: the warning fires whichever current is larger, and a device within the larger current's maximum is MARGINAL with the question that clears it first (hand cases 3 and 34). The ruling named the nameplate-under-table case; the same is built the other way, with the nameplate over the table, because the same question clears it (hand case 4).
4. Wound rotor motors got a warning asking for a design letter the calculator refuses. Fixed: no warning there, and a step says why it is 60 C (hand case 37).
5. A dual-element fuse over 600 A got a 300 percent ceiling. Fixed: 225 percent at any size, checked against the 2023 text (hand case 35). The non-time-delay side was right and stands (hand case 24). (Superseded: the printed 430.52(C)(1)(b) gives 300 percent to any fuse in the 601 to 6,000 A class, dual-element included; see hand case 35.)
6. "Premium efficiency" with design letter A or C was refused. Fixed: it runs on the squirrel cage row, and 1100 percent is used only for a motor known to be design B. "Energy efficient" alone now runs (hand cases 22, 28, 36).
7. A slow motor between 1.3 and 1.5 times the table, kind not said, was refused with the wrong question. Fixed: the message also asks for the rpm (hand case 38).
8. This page said notes were ignored; the calculator refuses them. Fixed on this page.
9. Wording. The "75 C would allow the same wire" line is gone. A device over the ceiling names the maximum first (hand case 39). Kept, each because it leans safe: a time-delay Class CC fuse reads as dual-element, which the 2023 footnote puts in the non-time-delay column, so its maximum comes out lower; and the 0.5 times lower window, which lets a 460 V amps read on a 230 V job run at about 0.52 times on the smaller current.

**Closing check, 2026-11-19.** The second reader confirmed all nine findings above closed, and found six narrow things in the fixes:

- N1. Speed words were a closed list, so "three speed squirrel cage" got a clean PASS. Fixed: any "speed", "speeds", or "spd", or two numbers joined by a slash, is refused with one message (hand case 40).
- N2. "Efficiency" alone counted as energy efficient. Fixed: the class needs "energy efficient" or "premium" (hand case 41).
- N3. The rpm line printed under 0.5 times the table. Fixed: only over 1.3 and up to 1.5 (hand case 42).
- N4. "NEMA C face" was read as design C. Fixed: a letter counts only right after "design" (hand case 43).
- N5. With an rpm of 1,200 or more, the wording still said "one of those" and "neither". Fixed: "If it is not" and "If it is" (hand case 44).
- N6. Kind not said, a device between the two ceilings failed. Fixed together with finding 3: the device is judged from both currents, the same verdict stands, and different verdicts are MARGINAL naming the question and what each answer gives (hand cases 3, 34, 45).

Second closing check, same day: the reader confirmed N1 to N6 closed, and the both-ways rule matched its own arithmetic on 36 breaker sizes and six ordinary jobs. Three fixes:

- P1. The warning with an rpm of 1,200 or more given still said "one of those" or "neither". Fixed: "If it is high torque" or "If it is not high torque".
- P2. "Single speed" and the like were refused, and a voltage pair or horsepower slash was refused as a speed. Fixed: single-speed words run, a voltage or horsepower slash gets its own message, and an rpm pair is still a speed.
- P3. The floor was the current the maximum came from. Fixed: the floor is the nameplate current in every case. Hand case 25 moved: 30 A still fails, now against 32 A, and 32 A now passes. Hand case 46 is new. The 30 A breaker under the table with the kind not said, listed as a known effect of N6, now passes on the maximum alone.

**Outside review by GPT-6 Astra, 2026-11-20.** Astra answered "no". Seven findings, all fixed:

1. "Slip ring" and "woundrotor" ran as squirrel cage and passed a 90 A breaker. They are wound rotor now: 60 A maximum, and 90 A is MARGINAL under the 136 A ceiling (hand case 47).
2. "Fed by VFD" and "Dahlander" passed. Drive words are refused with the drive message, and multispeed winding words with the multispeed reason (hand case 48).
3. A nameplate too small to make the horsepower passed. The power check refuses it (hand case 49). The 0.5 window stays for small motors.
4. A wire that met the code minimum from the table current failed against the larger current. It is MARGINAL now, with both figures, and the disconnect shows the code minimum and the better job (hand case 50). The overload still uses the nameplate.
5. A design letter in the type words did not set the wire column. It acts everywhere now (hand case 51).
6. A time-delay Class CC fuse failed in the dual-element column. Class CC is judged at 300 percent, and an unclassed time-delay fuse in the gap is MARGINAL (hand case 52). This replaces the second read's "kept" note on Class CC.
7. A shown disconnect minimum rounded down. Shown minimums round up now (hand case 53).

Confirming read, 2026-11-20. Astra confirmed all seven closed and found three more, all fixed:

1. Kind not said, a wire that carries 125 percent of the table current and not of the higher nameplate failed. It is judged both ways now, like the devices: MARGINAL with the question when the two differ, FAIL only when it fails both ways (hand case 54). The reader's ordinary job q2 (7.5 hp at 208 V, #10) moved from FAIL to MARGINAL for this reason.
2. "Belt drive" and "direct drive" were refused as drive-fed. Only words that mean an electronic drive are refused now; a bare "drive" runs with a warning (hand case 55).
3. A 60 A Class CC fuse passed. Class CC over 30 A is refused (hand case 56).
4. Last read: "squirrel cage fed by an electronic drive" passed with only a warning. "Drive" now refuses unless it is plainly mechanical, and the warning path is gone (hand case 55).
5. Last read: "inverter duty" was refused as drive-fed. With across-the-line words it runs; alone it is refused with the question that settles it (hand case 55).
6. Astra's check: "inverter duty squirrel cage, direct on line" was refused. The words for across the line now include direct on line, DOL, ATL, line started, FVNR, FVR, and contactor.
