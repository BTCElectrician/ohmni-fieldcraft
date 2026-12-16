# Input Contract: one-line-study

This is the whole agreement for the one-line study: every input it takes, what each one has to agree with, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused, and so is a note, a comment, or a key that starts with an underscore.

The study puts three checks on every board of a job: the fault current against the gear's interrupting rating, the load against the feeder and its breaker, and the voltage drop from the source. The fault side follows `contracts/fault-current.md` to the letter, and this page does not repeat it. Higher fault current is the safe side there. On the other two checks, more load and more drop are the safe side.

## What it covers, and what it does not

In the `source` object, use `three_phase_source` equal to `single_grounded_wye` only when the one-line and nameplate confirm one transformer with a grounded-wye secondary. Omit it on single-phase. Missing three-phase evidence puts the fault check on HOLD. Stop for any transformer bank, open or closed delta, high leg or unequal units at any voltage. Never sum nameplates or apply one unit’s impedance to an entire bank. Request a separate winding-specific study. On three-phase systems from 220 through 250 V, the 1.5× lighting-winding estimate illustrates one scenario. It cannot bound the unbalanced fault. Report HOLD even when the estimate is below the rating. Preserve any failure on the worked three-phase duty.

One transformer feeding alone, and the tree of boards below it, **all at one voltage**. Every board is fed from one board above it.

**A transformer below the main ends the study.** A 480 to 208 V step-down is the most common thing on a real job, and everything below it is at another voltage: its amps, its drop, and its fault current are all different. It is its own study, started from that transformer. The questions ask whether there is a transformer anywhere below the main. A board is refused by name when:

- its name or description says transformer, xfmr, xfrmr, or step-down, except right after "feeds", "feeding", "serves", "serving", or "supplies" (up to three plain words between, none of them via, through, from, by, fed, off, behind, after, below, or under: "Feeds lighting isolation transformer T-2" runs). Those words say what the board feeds, and that board runs: "Feeds XFMR T-2 (480-208)" is a panel. "To" and "for" do not: "Panel for 2nd floor, transformer fed" and "Loads to roof, via XFMR T-4" are refused.
- its name is a transformer tag: TX, XF, XFR, or XFMR followed by a dash or a number. "T-2" and "TR-2" are left to the question, since panels carry those names too.
- its name or description gives a voltage from a different system than the study's, except within three words after one of those feed words. The study's own family: on 480 V, 480, 460, 440, 277, and 265; on 208 V, 208, 200, 120, 115, and 230 (a nameplate that runs on 208); on 240 V three-phase, 240, 230, 220, 208 (the high leg), 120, and 115; on 240 V single-phase, 240, 230, 220, 120, and 115 (line to neutral on single-phase is half the voltage; 115 is a nameplate on a 120 V leg); on 600 V, 600, 575, 550, and 347. A wye pair ("480Y/277", "277/480", "120/208", "120/240") is read number by number as its system: "120/208 panel" is refused on a 480 V study and runs on a 208 V one, and "208Y/120" and "208 Y/120" read the same way. On a 240 V three-phase study 208 on its own is the high leg, but the pair 120 with 208 is a wye system and is refused. A voltage is a number with V, VAC, or volts after it (with or without a space or a dash, "208V3PH" and "208.0 V" count), or a pair like 120/208, 480-208, or 480 to 208: "Room 208" is not a voltage. The refusal says: "If this board is at the study's voltage and that number is only a nameplate, leave the voltage out of the description. If the board is at another voltage it is behind a transformer and is its own study." A kVA size alone is a load: "Kitchen, 75 kVA" runs.

It does not do two sources, a tie, a generator in parallel, a loop, or a board fed from two places.

Said out loud on every worksheet, because each one moves an answer:

- Loads are added straight across with no demand factors. Give each board's calculated load off its panel schedule, not its connected load.
- Ampacity is the table value at the terminal column. A derate for ambient, or for more than three current-carrying conductors in a raceway, is not counted: run wire-derating.
- On a circuit over 100 A with #14 through #1 wire, the lug may still be a 60 C lug: read it.
- The drop is to the board. The branch circuits beyond it are not in it.
- A feeder tap is entered with the device at the tap's own end, not the breaker upstream of it, and with `feeder_is_tap` true. The word "tap" in the board's name or description counts the same, but "not a tap", "no tap", and "non-tap" do not, and `feeder_is_tap` false, when given, wins over any word. A tap conductor does not get the next size up: its ampacity has to be at or above the device at its end, believed to match 240.21(B), which rules out 240.4(B) for taps. The tap rules themselves, its length and its size against the device upstream, are not checked.
- A single-phase board on one hot and the neutral is refused, on a three-phase or a single-phase source: its words say line to neutral, L-N, L/N, "one hot", or "hot and neutral". A single-phase board whose words name only the study's line-to-neutral voltage (120 on 208 or 240, 277 on 480, 347 on 600, half the voltage on single-phase) and no line-to-line voltage is refused too, with both ways out: "If this board is on two hot wires, leave the voltage out or give both, like 120/208. If it is on one hot and the neutral, it is not worked here: the amps and the drop are worked at the line-to-neutral voltage." Two-wire alone is not line to neutral, and "two hot" always runs. A three-phase board with any of these words runs: "480 V three-phase panel serving line-to-neutral loads" is worked. A single-phase board is worked on two hot wires at the study's voltage; one hot and the neutral carries more amps and drops more.
- A three-phase board below a single-phase board is refused: it needs three hot wires and that board has two. The refusal asks which board feeds it.
- Motors in horsepower on a single-phase board are refused: the motor table here is three-phase only, and a single-phase motor draws far more (10 hp at 208 V is 30.8 A on the three-phase table and 55 A single-phase). Give the nameplate amps as `motor_load_amps`.
- Neutral current and harmonic loads are not counted.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `source` | The transformer, the utility, and the motors | Yes | Every transformer, utility, and motor input of `contracts/fault-current.md`, read by the same code, plus `name`, `terminals_rating`, `terminals_device_type`, and on a Chicago run `chicago_main_is` | Everything that page says. `main_amps` is also checked against the whole load |
| `buses` | The boards, as a tree | Yes, at least one | A list. Each board lists the boards it feeds under `children` | Names are unique and not blank, and none is "terminals", "transformer", or the source's name |
| board `name` | The board's name off the drawings | Yes | Words | Refused when it names a transformer or carries a transformer tag |
| board `description` | What it serves | No | Words, shown on the picture | Refused when it names a transformer |
| board `feeder` | The run that feeds it | Yes | The fault-current page's wire inputs: `length_ft`, `material`, `size`, `conduit`, `sets`. Or "close coupled" (also "bused", "bus") for gear bolted together. Or "busway" (also "bus duct") for a run of busway | See "Bus" |
| board `phase` | How the board is fed, on a three-phase source: 3 for three hot wires, 1 for a single-phase board on two of them | On a three-phase source, yes on every board that gives a load over 0 in any form or lists motors. The refusal asks whether the board is three-phase or single-phase. A board with no load needs none | `core.phase_of` | See "A board's load" |
| board `interrupting_rating`, `device_type` | The gear | No | As on the fault-current page, device words included | A board with no rating is not checked for fault current, and the answer counts it |
| board `breaker_amps` | The breaker or fuse at the head of its feeder. On a tap, the device at the tap's own end | No | 15 to 6,000 | The load on it, the feeder it protects, and the terminal column. A board with no breaker is not checked for either, and the answer counts it |
| board `load_amps`, `load_kva`, or `load_kw` | The board's own calculated load, not counting the boards below it and not counting the motors listed on it | No. One form only | Amps 0 to 10,000; kVA and kW 0 to 5,000 | See "A board's load" |
| board `load_pf` | The load's power factor | With `load_kw`. Otherwise no | 0.5 to 1.0 | With none, the drop is worked at the angle that gives the most drop |
| board `motor_load_amps` or `motors_hp` | The motors on that board | No | As on the fault-current page | They count toward the fault current and are added to the board's load |
| board `terminals_marked_75c`, `terminals_marked_60c_only` | How the lugs are marked | No | `calc_continuous_load.terminal_marking` | Both together are refused |

**Taken out, on purpose:** `load_confirmed`, `motor_load_confirmed`, `load_phase`, and `target_vd_percent`. The first two lifted a refusal on their say-so. `load_phase` asked about the loads when what matters is how the board is fed. The drop target is now the code's own two lines.

## A board's load

- **Its own load** is the load they gave plus the full-load amps of the motors listed on that board, and a step shows both. The question says so: give the load without the motors, and list the motors.
- **In kVA or kW:** a three-phase board divides by V x 1.732. A single-phase board divides by V. A three-phase panel full of single-phase appliances is a three-phase board.
- **The load through its feeder** is its own load plus every board below it, added straight across as amps. Three-phase amps and single-phase amps are carried apart, because they drop differently.
- **A light feeder is not refused.** When the load through a feeder is under 2 percent of its ampacity, a warning says to read the load back: if it was meant in kVA, the loading and the drop below it are both different. The answer lists the boards that got that warning.
- **A board that lists motors has given its load:** its load is its motors.
- **A board with boards below it and no load of its own** is taken as carrying only what is below it, and a step says so.
- **A silent board** has nothing below it, no load, and no motors. A panel exists to carry load, so its load is unknown, not zero. Its own loading and drop are not checked, and the answer counts it. Every point above it carries a lower limit: see "Boards that gave no load".

## Bus

- **Close coupled.** Gear bolted to the gear above it. It has the fault figures of the board above, no drop, and no loading check.
- **Busway.** A run of bus. It adds no impedance to the fault current, which leans high. Its own drop is not worked and its own ampere rating is not an input, so the drop at that board and every board below it is MARGINAL, and its loading is not checked and the answer says so. There is no honest bound for the busway's drop, so the reason says what to do: "The drop shown does not count the busway. Add the busway's drop from the maker's table at this load."

## The motors, for fault current

Motors on some boards and silence on the rest must never lower the figure, and neither must giving more information. Every comparison here is by the current the motors feed into a fault, 4 times their amps, or 6 times for a motor of 50 hp or more, never by plain amps.

- With a figure at the source: the larger of what it feeds and what the boards' motors feed.
- With none at the source, and a motor input on every board, zero included: the boards' motors.
- With none at the source, and any board silent about motors: the whole transformer is counted, as on the fault-current page, or the boards' motors when they feed more. A step names the silent boards. When every board gave its load, zero included, the whole transformer is held to the job's whole load: motors cannot draw more than everything on the job. A board that lists motors and no other load has given its load. A board with boards below it and no load of its own has not, and the step names it as what stopped the hold.
- Held to the job's load, the listed motors of 50 hp or more still feed in at 6 times: the held figure is 6 times those amps plus 4 times the rest of the job's load.
- Motors given as `motor_load_amps`, at the source or on a board, are worked both ways for the fault, as on the fault-current page: 4 times at the light end, 6 times at the heavy end. A pass only at the light end is MARGINAL and asks for the motors as a list of horsepower.

The 1.5 times full-load cap applies to the total.

## The checks

- **Fault current** at the transformer and at every board, by the fault-current page: two figures, the unbalanced fault or its bound, the multiplying factor, 85 and 100 percent, and every doubt on that page.
- **A board in the wrong place, worked as a bound.** A feeder that carries more than the feeder of the board above it, or a breaker larger than the breaker above it, is ordinary when a far panel's feeder was upsized for drop. So that board is also worked as if fed from the transformer's terminals over its own feeder: the most it can see wherever it is really fed from, the gear at the terminals included. A long upsized run still passes clean, since its own length holds the figure down. Every board below it is worked on the same bound. If a board's state on the bound is the same as its state as entered, there is no doubt. If the bound is worse, it is MARGINAL: "If this board is fed from X and not from Y it sees Z A. Check the one-line for which board feeds it." Close-coupled gear and busway are looked through. This is the same bound, in the same code, as the chain bound on the fault-current page.
- **Feeder loading:** the load through the feeder over its ampacity at the terminal column, times sets. Under 80 percent passes. 80 to 100 is MARGINAL, and the reason says what settles it: "If this load already counts its continuous part at 125 percent, it is within the rating. If it does not, run continuous-load with the continuous part." On a board whose load is all motors: "If this load already counts the largest motor at 125 percent, it is within the rating. If it does not, run motor-circuit."
- **Over 100 percent.** On a board's own load, with nothing below it, that FAILS. On a sum of two or more boards the largest single board's own load under that point is a floor: if it alone is over the limit, it FAILS, however many boards are added to it. Only then does the sum rule apply. A sum is an upper limit, since loads do not all peak together: over 100 and up to 125 percent is MARGINAL, with "added straight across; the calculated load decides", and over 125 FAILS. This rule is the same for a feeder, a breaker, the main, and the transformer.
- **Boards that gave no load.** A silent board cannot carry more than its breaker, or its feeder's ampacity at the terminal column when it has no breaker. With no `phase` it is bounded as a single-phase board, the worse drop factor, 2. Every point whose own path from the source carries it (the feeder, the breaker, the main, the transformer, and the drop at every board below a feeder that carries it) is worked again with the silent board at that figure, at the worst angle for the drop. If the point's state is the same with the bound as without it, there is no mark. If the bound is worse, a pass is MARGINAL: "At least X A, and up to Y A with LP-1C at its 100 A breaker. No load was given for LP-1C. Give its load." A failure stays a failure. A silent board with neither a breaker nor a feeder (close coupled or busway) has no bound and marks every point on its path as a lower limit. The answer, the summary, and the warnings call such a mark "at least X A, no load given for ...", never "load over nameplate" or "80 percent or more".
- **A figure at a line** prints enough digits to show which side it is on: 125.4, not 125.
- **The terminal column:** with a breaker, 60 C at 100 A and under, and on #14 through #1 wire on any breaker (110.14(C)(1)(a): terminals for those sizes), unless the lugs are marked 75 C; 75 C over 100 A on 1/0 and up. With no breaker, the same rule on the feeder's own 75 C ampacity and size. A lug marked 60 C only is 60 C. When the feeder fails against its breaker only because the marking was not said, and passes marked 75 C, it is MARGINAL asking to read the lugs, not FAIL (table check round three, 2026-11-20).
- **Load on its breaker:** the same bands.
- **Feeder against its breaker:** the feeder's ampacity at the terminal column has to be at or above the breaker, or the breaker has to be the next standard size up at 800 A and under. The small-conductor limit applies. Anything else FAILS, with one exception: on a board that carries motors, its own or on the boards below it, a breaker larger than the feeder is MARGINAL up to the motor feeder bound, because a motor feeder's device may be larger than its wire, and the reason says to run motor-feeder for the exact figure: this is a coarse bound. The bound is 3 times the largest motor fed through that feeder, plus the other motors, plus the rest of the load through it (believed to match 430.62 and 430.63; 3 times is the largest column of the motor table for a device on a feeder). Motors given as one figure in amps count as one motor for the 3 times bound, but they do not say how big the largest is: the upper bound is the larger of 3 times them and, with the largest taken at 100 A at 4 times and the rest beside it, the motors plus 300 A, plus the other load. Over the 3 times bound and within that upper bound is MARGINAL, asking for the motors as a list of horsepower and to run motor-feeder; a FAIL only over it. Over the bound and up to 4 times the largest motor plus the rest is MARGINAL when the largest motor is 100 A or less: an inverse time breaker may go to 400 percent when the smaller one will not start it (believed to match 430.52(C)(1) Exception 2, carried into 430.62); run motor-feeder for the exact figure. Over that it FAILS, unless a silent board sits at or below that board: then the bound is a lower limit, since the unknown load would raise it, and a breaker over it is MARGINAL: "the bound is at least X A. No load was given for A. Give its load."
- **The main:** the whole load over `main_amps`, by the same bands.
- **The transformer:** the whole load over its nameplate full-load amps. At or under passes: a transformer is rated to carry its nameplate. Over follows the rule for a sum.
- **Voltage drop** on each feeder: (1.732 x three-phase amps + 2 x single-phase amps) x length / 1000 x (R x power factor + X x sine) / sets, R at 75 C, as a percent of the secondary voltage, added up from the source. On a single-phase source every amp takes the 2.
- **The drop's two lines.** At or under 3 percent passes. Over 3 and up to 5 is MARGINAL: it leaves little for the branch circuits, and a larger feeder or a shorter run clears it, or a branch drop that keeps the two together at or under 5 percent. Over 5 FAILS. These are the two figures in the code's notes on drop, 3 for a feeder and 5 for feeder and branch together.
- **The drop's wire column.** Steel wins. Any raceway that names steel (EMT, IMC, RMC, GRC, steel, galvanized) takes the steel column whatever else it says: "rigid steel conduit with PVC jacket" is steel. Rigid takes the steel column too, a PVC coating included; "rigid PVC" and "rigid nonmetallic" are PVC. Plain PVC takes the PVC column. Any other raceway takes the steel column with R raised 15 percent, and a step says so: aluminum conduit runs about 10 to 14 percent over steel in resistance at the large sizes. Open overhead wire (overhead, open wire, aerial, messenger) has two to three times the reactance of any column here, so its drop is not worked, and the drop at that board and every board below it is MARGINAL with the reason. The fault current takes its own column, by the fault-current page.

## What every answer says

- The boards with a failed check, then the boards that are MARGINAL, each with what. A failed transformer or main is listed first. It never says "none" while anything failed or went unchecked.
- Four counts, out of how many: checked against an interrupting rating, the transformer's terminals included; checked for loading; checked for drop; checked against a breaker.
- The worst drop and where. The whole load against the main and against the transformer.
- The boards that got the light-feeder warning, and the boards that gave no load.
- At every board, the board it is fed from. Where a bound reads worse, the duty if fed from higher up.
- Everything the fault-current page has an answer say, the duty with no motors and the duty on the infinite bus included, where that page shows them.

## What the questions ask

Everything the fault-current page asks about the transformer, the main, the utility, and the motors, and the rating of the gear at the transformer's secondary. Whether there is a transformer anywhere below the main. Then, board by board: its name, which board feeds it, the wire or the bus, whether it is a three-phase board or a single-phase one, the breaker at the head of its feeder and whether that feeder is a tap, its calculated load without its motors, its motors, and the gear's rating. Lengths are one-way and read back digit by digit.

## Hand cases the calculator has to hit

Worked in a script that does not import the calculator.

The **example**: a 1,500 kVA, 480 V, three-phase, 5.75 percent transformer named T1, `main_amps` 2,000, `motor_load_amps` 450. All wire copper.

| Board | Fed from | Feeder | Breaker | Own load | Phase | Rating |
| --- | --- | --- | --- | --- | --- | --- |
| MSB | T1 | 25 ft, five sets of 600, steel | | | | 65,000 |
| DP-1 | MSB | 160 ft, two sets of 500, steel | 800 | 480 A at 0.85 | 3 | 42,000 |
| DP-2 | MSB | 45 ft of 600, steel | | 60 A at 0.9 | 3 | 22,000 |
| LP-2A | DP-2 | 110 ft of #1, steel | 125 | 95 A at 0.95 | 3 | 14,000 |
| LP-2B | DP-2 | 175 ft of 1/0, steel | 125 | 110 A at 0.95 | 3 | 14,000 |
| DP-3 | MSB | 520 ft of 1/0, PVC | | 45 A at 0.9 | 3 | 22,000 |
| LP-3A | DP-3 | 300 ft of #3, PVC | | 80 A at 0.95 | 3 | 10,000 |
| DP-4 | MSB | 120 ft of 400, steel | | 230 A at 0.9 | 3 | 22,000 |

Every board that gives a load is a three-phase board, `phase` 3, which the contract now requires on each of them (ruling U4). MSB gives no load of its own and needs none. Full-load 1,804.2 A. Motors feed 4 x 450 = 1,800 A at every point.

| # | Job | Answer |
| --- | --- | --- |
| 1 | The example | Whole load 1,100 A: 55 percent of the main, 61 percent of the transformer. MSB: 52 percent of 2,100 A; fault duty 41,623 A, 64 percent. DP-1: 63 percent of 760 A, 60 percent of its breaker, drop 0.78; duty 25,013, 60 percent. DP-2: 265 A through it; duty 29,766, 135 percent of 22,000: FAIL. LP-2A: duty 13,742, 98 percent, MARGINAL; drop 0.90. Its #1 feeder, lugs not said, is held to 60 C, 110 A: 95 A is 86 percent, MARGINAL, and against the 125 A breaker it is MARGINAL asking to read the lugs (130 A marked 75 C). LP-2B: 88 percent of its 125 A breaker, MARGINAL; duty 11,844, 85 percent, and at the heavy end of the 450 A of motors in amps (6 x 450, 900 A more) 12,744, 91 percent: MARGINAL. LP-2A and DP-4 carry the same heavy-end reason, already MARGINAL. DP-3: 83 percent of 150 A, MARGINAL; drop 3.08 percent, MARGINAL. LP-3A: #3 at the 60 C column is 85 A, 94 percent, MARGINAL; drop 5.27 percent: FAIL. DP-4: duty 21,130, 96 percent, MARGINAL; 69 percent of 335 A. Eight of nine checked for fault current, since the transformer's terminals were given no rating; eight of eight for loading and for drop; three of eight against a breaker |
| 2 | `target_vd_percent`, `load_phase`, `load_confirmed`, or `motor_load_confirmed` on the example. `connection` or `x_r` in the source | Each refused as an input it does not take, with one line on why |
| 3 | The example with DP-4's load given as `load_kva` 75. With no `phase`, then 3, then 1 | No phase: refused, and it asks. Three-phase board: 90.2 A, drop 0.21 on its feeder. Single-phase board: 156.25 A, 47 percent of 335 A, and its feeder's drop takes the 2: 0.41 |
| 4 | The example with `motor_load_amps` 65 at the source, DP-4's load 40 A, and `motor_load_amps` 65 on DP-4. Then with no motor input at the source | DP-4's own load is 40 + 65 = 105 A, and a step shows both: 31 percent of 335 A. Motors feed 4 x 65 = 260 A. MSB duty 39,905. DP-4 duty 19,590, 89 percent, MARGINAL. With nothing at the source, seven boards are silent and MSB gave no load, so the whole transformer is counted: 7,217 A, and a step names the silent boards. DP-4 duty 26,547, 121 percent: FAIL |
| 5 | The example with nothing at the source and `load_amps` 0 on MSB, so every board gave a load | The whole transformer is held to the job's 1,100 A: motors feed 4,400 A. MSB duty 44,522, 68 percent. DP-2 duty 32,408, 147 percent: FAIL. DP-4 duty 23,730, 108 percent: FAIL |
| 6 | The example with 125 A of motors at the source, and on LP-2B no load, one 100 hp motor, a feeder of 190 ft, and a rating of 10,000 | The 100 hp motor is 124 A and feeds 6 x 124 = 744 A, more than the source's 4 x 125 = 500 A. 744 A is used. LP-2B duty 10,220, 102 percent: FAIL. Its own load is the motor, 124 A: 83 percent of 150 A, MARGINAL, and since its load is all motors the reason points to motor-circuit |
| 7 | The example with DP-2's own load 3 A and its two lighting panels left off | Runs. 3 A through a 420 A feeder is under 2 percent: a warning to read it back, the answer lists DP-2, and the loading check passes |
| 8 | The example with DP-4's `conduit` "aluminum conduit". Then "PVC coated rigid" | Aluminum conduit: fault on the PVC column, duty 22,718, 103 percent: FAIL. Drop on the steel column with R raised 15 percent: 0.57 on the feeder, 0.66 from the source, and a step names both columns. PVC coated rigid is steel for the drop: 0.53 and 0.61 |
| 9 | The example with DP-3's `conduit` "overhead" | The drop on DP-3 is not worked. DP-3 and LP-3A read MARGINAL for drop, with the reason. Their fault and loading checks are unchanged |
| 10 | The example with DP-1 at 600 A, and DP-4 at 950 A on three sets of 500. Then DP-4 at 1,150 A | 1,940 A in all: 97 percent of the main, MARGINAL; 108 percent of the transformer, a sum, MARGINAL, the calculated load decides. MSB 92 percent, MARGINAL. With 1,150 A: 2,140 A, 107 percent of the main and 119 percent of the transformer, both MARGINAL as sums; MSB 102 percent, MARGINAL as a sum; DP-4 is 101 percent of its own feeder on its own load: FAIL |
| 11 | The example with MSB's `feeder` "close coupled". Then "busway" | Close coupled: MSB has the transformer's figures, duty 43,610, 67 percent, and no loading or drop check. DP-1 duty 25,526, drop 0.69. DP-2 duty 30,716, 140 percent: FAIL. Busway: the same fault figures, and the drop at every board is MARGINAL because the busway's own drop is not worked, except LP-3A, whose worked drop is already 5.18 percent: a failure stays a failure |
| 12 | The example with LP-2A's breaker 150, then 175. Then 175 with a 25 hp motor on LP-2A | #1 carries 130 A. 150 is the next standard size up: passes, with the note on its conditions. 175 FAILS. With a 25 hp motor (34 A) on the board the motor feeder bound is 3 x 34 + 95 = 197 A, and 175 is under it: MARGINAL, run motor-feeder for the exact figure |
| 13 | The example with DP-4 moved under LP-2A | DP-4's 400 kcmil feeder (335 A) carries more than the #1 above it, so DP-4 is also worked as fed from the transformer's terminals over its own 120 ft of 400. As entered: duty 11,074, 50 percent. On the bound: 21,488, 98 percent, worse: MARGINAL, "If this board is fed from T1 and not from LP-2A it sees 21,488 A". LP-2A now carries 325 A on 130 A of wire, 250 percent: FAIL, sum or not |
| 14 | A board named "T2" with the description "75 kVA 480-208 transformer". Boards named "XFMR-2", "TX-2", "XF-2", "XFR-2". Descriptions "Step-down to 208", "Transformer T3", "45 kVA 480-208". Then boards named "T-2" and "TR-2", and descriptions "Kitchen, 75 kVA", "Kitchen equipment, 45 kVA calculated", "Feeds XFMR T-2 (480-208)", and "Kitchen, 75 kVA, 480Y/277" | The first eight are refused: a transformer below the main is its own study. The last six run: a name the question covers, a kVA size alone, what a board feeds, and a kVA size with the study's own voltages |
| 15 | Single-phase: 167 kVA, 240 V, 1.8 percent, `main_amps` 600, `motor_load_amps` 0. Panel A: 50 ft of 4/0 aluminum in PVC, breaker 200, 150 A at 0.9, molded case rated 22,000 | 150 A on 180 A, 83 percent, MARGINAL. 75 percent of its breaker. Drop 0.67 percent, counted out and back. Fault: line to line 17,653 A, 80 percent, passes |
| 16 | The example with every `breaker_amps` left off | The answer says zero of eight boards had a breaker to check, and the picture does not say every limit was checked |
| 17 | The example with DP-4's load and `phase` left off: no load, no motors, nothing below it. Then on a 1,000 A breaker. Then fed by busway. Then with 50 A of motors on DP-4, a `load_pf`, and no load | The first is silent: not checked for loading or drop, seven of eight, and the answer names it. Its bound is its feeder, 400 at 75 C, 335 A: MSB 1,205 A of 2,100, the main 60 percent, no state moves, no mark. On a 1,000 A breaker the bound is 1,000 A: MSB up to 1,870 A (89 percent) and the main up to 94 percent, so MSB, the main, and the transformer read MARGINAL, "At least 870 A, and up to 1,870 A with DP-4 at its 1,000 A breaker"; the drops do not move. Fed by busway with no breaker it has no bound, and every point on its path is marked "at least". With motors it runs: its motors are its load, 50 A on 335 A, and it is not silent |
| 18 | Two boards with one name, a board named "T1", a board whose name is three spaces, a board with two load forms, `load_kw` with no `load_pf` | Each refused, and says what to give |
| 19 | The example with LP-2A on a 400 A breaker, its 95 A load, and 2 A of motors. Then with LP-2A1 below it: 20 ft of #6 in EMT, 60 A breaker, no load | The motor feeder bound is 3 x 2 + 95 = 101 A. 400 is over it: FAIL, the same as with no motor. With silent LP-2A1 below, the bound is at least 101 A: MARGINAL, "No load was given for LP-2A1. Give its load." |
| 20 | The example with DP-1 at 700 A on a 600 A breaker. Then with LP-1A below it: 5 A on 40 ft of #12 in EMT, 20 A breaker | Alone: 117 percent of its own load, FAIL. With the 5 A panel below it, 705 A is a sum, but DP-1's own load alone is 117 percent: FAIL however many boards are added |
| 21 | The example with DP-4 at 400 A on its 400 kcmil (335 A), and LP-4A below it: 20 A on 40 ft of #6 in EMT, 60 A breaker | 420 A on 335 A prints 125.4 percent, and DP-4's own load alone is 119 percent: FAIL |
| 22 | The example with no load and no motors on LP-2A and LP-2B. Then the first read's o5 (case 27's job with LP-2B and LP-2C silent) | Both silent. At their 125 A breakers DP-2 carries up to 310 A of 420 (74 percent), the main up to 52 percent: no state moves, no mark. In o5, LP-2B and LP-2C at their 100 A breakers put DP-2 at up to 390 A on its 380 A feeder and 400 A breaker: both MARGINAL, "At least 190 A, and up to 390 A with LP-2B at its 100 A breaker and LP-2C at its 100 A breaker". Nothing else is marked |
| 23 | The example with LP-3A's `phase` left off. Then 1 | No phase: refused, and it asks whether LP-3A is three-phase or single-phase. 3 gives the example's 5.27 percent drop at LP-3A; 1 gives 5.90 |
| 24 | The example with nothing at the source, MSB `load_amps` 0, and three 100 hp motors on DP-4 (124 A each) | Every board gave its load: the whole transformer is held to the job's 1,472 A. The listed 100 hp motors still feed at 6 times: 6 x 372 + 4 x 1,100 = 6,632 A. MSB duty 47,012, 72 percent. DP-2 34,677, 158 percent: FAIL. DP-4 25,962, 118 percent: FAIL |
| 25 | The example with DP-4's `conduit` "rigid steel conduit with PVC jacket" | Steel wins: the steel column for the drop, 0.53 on the feeder and 0.61 from the source, the same as "PVC coated rigid" |
| 26 | 750 kVA, 480 V, 5.75 percent, `main_amps` 1,200, `motor_load_amps` 150, terminals rated 65,000. MDP close coupled, no load. DP-2: 80 ft of 3/0 in EMT, 200 A breaker, 60 A, rated 35,000. LP-2F below DP-2: 600 ft of 4/0 in PVC, 100 A breaker marked 75 C, 70 A, rated 22,000. LP-2G below LP-2F: 30 ft of #6 in EMT, 60 A breaker, 30 A, rated 10,000. DP-3: 150 ft of 600 in EMT, 400 A breaker, 250 A, rated 35,000. Every loaded board `phase` 3 | LP-2F's 4/0 (230 A) carries more than DP-2's 3/0 (200 A): worked again as fed from the terminals over its own feeder (MDP is close coupled, so the figures are the same). LP-2F 5,335 A, 24 percent as entered, 5,939 A, 27 percent on the bound. LP-2G 4,639 A, 46 percent, and 5,077 A, 51 percent. The same states: both pass clean |
| 27 | 1,500 kVA, 480 V, 5.75 percent, `main_amps` 2,000, no motor figure, terminals rated 65,000. MSB: 30 ft, five sets of 600 in rigid, `load_amps` 0. DP-1: 140 ft, two sets of 500 in EMT, 800 A breaker, 520 A at 0.88. DP-2: 90 ft of 500 in EMT, 400 A breaker, 120 A at 0.9, rated 35,000. LP-2A, LP-2B, LP-2C below DP-2: #1 in EMT at 80, 120, and 160 ft, 100 A breakers, 70, 65, and 50 A at 0.95, rated 14,000. MCC-1: 110 ft, two sets of 350 in EMT, 600 A breaker, motors 50, 50, 40, 30, 25, 25, 15, and 10 hp, no other load, rated 42,000 | MCC-1 has given its load: its motors, 325 A. Every board gave its load, so the whole transformer is held to the job's 1,150 A, with the two 50 hp motors at 6 times: 6 x 130 + 4 x 1,020 = 4,860 A. LP-2A 17,634 A, 126 percent, FAIL. LP-2B 15,119 A, 108 percent, FAIL. LP-2C 13,386 A, 96 percent, MARGINAL |
| 28 | 500 kVA, 480 V, 5.2 percent, `main_amps` 800, motors 60 A. MDP close coupled. DP-1: 60 ft of 500 in EMT, 400 A breaker; below it LP-1A 70 A and LP-1B 60 A, and LP-1C, 120 ft of #3 on a 100 A breaker, no load. MCC-1: 100 ft of 3/0 in EMT, 225 A breaker, motors 40, 25, 15, 10 hp | LP-1C's load never passes through MCC-1's feeder, so MCC-1's drop is not touched. At its 100 A breaker it moves no state on its own path. One MARGINAL in the job: MCC-1's breaker over its feeder, within the motor feeder bound |

## Review record

One independent review on 2026-11-19 (Opus 5.5, extra-high effort) worked all 14 of the first contract's hand cases and 13 jobs of its own in a separate script. Fault duties matched within a hundredth of a percent and drops within a hundredth of a point. The math was right. The first contract leaned unsafe in ten places and too heavy in four, and this page is the revision.

Leaned unsafe, now closed:

- A step-down transformer entered as a board ran with every 208 V number wrong. It is refused by name now, and asked about.
- Motors were compared in amps, so a 100 hp motor on a board lost its 6 times and giving more information lowered the answer. They are compared by what they feed.
- The main was never checked against the load.
- A board's load was the larger of its load and its motors. They are added now, and the question says to give them apart.
- The 5 percent drop was held at the board, which leaves nothing for the branch circuits. The lines are 3 and 5.
- A board drawn under the wrong board read low and said nothing. (The first fix marked every board below a larger feeder; the second read turned it into a bound.)
- A single-phase board on a three-phase job took the three-phase drop factor. (Only when its phase was given; the second read made the phase a must-have.)
- A run of busway counted no drop and said nothing.
- "PVC coated rigid" took the PVC column for drop. A job with no breakers read "none" and "every limit checked".

Leaned too heavy, now eased:

- A breaker larger than its feeder failed every motor feeder. With motors on the board it is MARGINAL up to the motor feeder bound and points to motor-feeder (motor-circuit until 2026-12-09).
- Loads added straight across failed a transformer at 111 percent of nameplate. A sum over the line, up to 125 percent, is MARGINAL.
- A kitchen's single-phase appliances on a three-phase panel read 1.73 times high. The question is now how the board is fed.
- Counting the whole transformer as motors ignored the job's own load. It is held to the whole load when every board gave one.

One sentence on the first page was backwards: aluminum conduit matches steel in resistance at small sizes and runs higher at large ones. The raise on R went from 10 to 15 percent to cover it.

**Second read, 2026-11-19.** A second independent reader matched hand cases 1, 3, 6, 8, 10, 11, 13, and 15 in a script that does not use the calculator, reproduced every closure above, and ran nine ordinary jobs. Thirteen findings, each ruled on:

- U1. Any motor on a board turned a breaker far over its feeder into MARGINAL. Fixed: the motor feeder bound, 3 times the largest motor plus the rest, a lower limit when a silent board sits below (case 19).
- U2. Adding a 5 A panel turned a board's own failure into a MARGINAL sum. Fixed: the largest single board's own load is a floor (cases 20 and 21).
- U3. Boards with no load left the boards above them, the main, and the transformer as clean passes. Fixed: those are lower limits, and a pass is MARGINAL (cases 17 and 22).
- U4. A board with a load in amps and no phase was taken as three-phase without a word. Fixed: phase is a must-have on every loaded board of a three-phase job. The example table, its built-in copy, and the skill gained it (case 23).
- U5. The held motor figure dropped the 6 times on listed motors of 50 hp or more. Fixed (case 24).
- U6. Transformer tags ran. Fixed narrowly: TX, XF, XFR, XFMR with a dash or a number are refused; T-2 and TR-2 are left to the question (case 14).
- U7. Rigid steel with a PVC jacket took the PVC column for the drop. Fixed: steel wins (case 25).
- H1. The wrong-place doubt marked a far panel whose feeder was upsized for drop. Fixed: a bound, the same code as fault-current's chain bound (cases 13 and 26). The first build took the nearest board whose feeder carries at least as much and passed case 13 clean; a follow-up took the first board on the branch, and the fault-current closing check took it to the terminals.
- H2. A motor-only board stopped the hold. Fixed: its motors are its load (case 27).
- H3. Busway drop stays MARGINAL, kept: there is no honest bound for it. The reason now says to add the busway's drop from the maker's table.
- H4. The 80 to 100 band, kept. The reason now says what settles it, and points to motor-circuit on an all-motor board.
- H5. Ordinary descriptions were refused as transformers. Fixed: a kVA size alone is a load, and what a board feeds is not the board (case 14).
- Words. The 3 to 5 percent drop says what clears it, and a figure at a line prints enough digits to show its side.

Overstated above, now corrected in place: the wrong-place fix and the single-phase fix.

**Closing check, 2026-11-19.** The second reader confirmed all thirteen findings above closed or acceptably kept. The silent-board fix and the transformer-word fix opened four things:

- N1. A silent board marked boards on other branches. Fixed: a point is marked only when a feeder on its own path carries the silent board's load (case 28).
- N2. The summary called an "at least" mark "load over nameplate" or "80 percent or more of its column". Fixed: it says "at least X A, no load given for ...", the main's line too.
- N3. One silent panel made about eight marks. Fixed: the silent board is worked at its breaker, or its feeder with no breaker, and only a point whose state moves is marked (cases 17 and 22). A silent board with neither still marks every point on its path.
- N4. "To" and "for" let transformer words through. Fixed: only feeds, feeding, serves, serving, and supplies right before the word. A voltage that is not the study's is refused too ("120/208 panel"). "Panel for transformer room" is now refused; the question covers it.
- Small. A busway board no longer prints "at least 0.00 percent" for its own drop.
- With the fault-current closing check, the wrong-place bound is taken from the transformer's terminals over the board's own feeder (cases 13 and 26).

**Second closing check, 2026-11-19.** The reader confirmed N1 to N4 closed and the wrong-place bound sound. Three more:

- P1. A plain system voltage was refused as a transformer ("MCC-1, 460 V motors" on 480 V, "120/240 V house panel" on a 240 V single-phase service, "230 V rooftop units" on 208 V). Fixed: only a voltage from a different system than the study's is refused, by the family above, and the refusal names both ways out.
- P2. A silent board with no `phase` was bounded as three-phase. Fixed: it takes the worse factor, 2, unless it gave its phase.
- P3. A board whose feeder and breaker were both marked for silent boards was named twice in the summary. Fixed: once.

**Confirming read, 2026-11-20.** The same reader confirmed P1 closed: 21 of 23 ordinary descriptions ran and 14 of 16 second systems were refused. It found three things, all fixed:

- "208Y/120" and "208 Y/120" were not read as a voltage, so a 208 V panel could run on a 480 V study with its drop figured on 480 V. The Y and the slash together are now read as a pair.
- "120/208 panel" ran on a 240 V three-phase study, because 208 is the high leg there. The pair 120 with 208 is a wye system and is now refused; 208 on its own still runs.
- "115 V receptacles" and "115/230 V well pump" were refused. 115 is a nameplate on a 120 V leg and now runs on 208 V and 240 V studies.

The reader then confirmed all three closed, reran its 39 descriptions with none wrong, and answered yes to reliance. Of 34 more spellings it tried, 6 were read wrong, and those are fixed too: "208 VAC" and "208VAC", "208V3PH" with no space, "208Y-120", and "120/208/240 V high-leg delta", which now runs on a 240 V delta study. The reader's scripts are in `second_read/confirm/`.

**Outside review by GPT-6 Astra, 2026-11-20.** Collin asked for a model from outside. Astra at high effort, read-only, worked nine jobs by its own arithmetic and seven fault duties, all matching, and ran 35 inputs aimed at a wrong pass and 14 honest ones. Its answer was no, for four things. All four held up against the code and are fixed:

- A1. More voltage spellings were not read: "208-V panel", "208.0 V panel", and "120 V / 208 V panel". Fixed in the pattern. Both numbers of a pair now have to be system voltages, so "100-200 A" is not a voltage.
- A2. A tap got the next size up: 130 A wire on a 150 A device at a tap's end passed. Fixed: `feeder_is_tap`, or the word "tap", and the allowance is gone.
- A3. A 120 V two-wire, line-to-neutral panel on a 208 V study was worked at 208 V: 57.7 A and 2.08 percent against a true 100 A and 6.25 percent. Fixed: refused by its words.
- A4. "Feeds 75 kVA transformer T-2" and "Feeds lighting transformer 480-208" were refused. Fixed: a kVA size or one plain word may sit between the feed word and the transformer. "Feeds roof via transformer" is still refused.

Reading a description for a voltage will always miss some spelling. The question about a transformer below the main is the first guard, and the description reading is the second. Astra's report and the prompt it was given are in `review_evidence/contract_reviews/one-line-study/astra/`. These fixes are unread.

**Outside review by GPT-6 Astra, 2026-11-20.** Six findings, all fixed:

- O1. 10 hp on a single-phase board at 208 V was read off the three-phase table, 30.8 A against 55 A single-phase. No single-phase table is keyed in the pack, so horsepower on a single-phase board is refused and the nameplate amps asked for.
- O2 and O6. "120 V two-wire panel, line to neutral" on a 240 V single-phase service, and "120 V L/N panel" on 208 V, ran; "208 V two-wire panel on two hot wires" was refused. Now the line-to-neutral words, or two-wire with only the line-to-neutral voltage, are refused on either source, and two hot wires run.
- O3. A three-phase board below a single-phase one ran. Now refused, asking which board feeds it.
- O4. A feeding B with 34 A of motors on B: B was MARGINAL and A failed. The bound counts every motor fed through the feeder: both MARGINAL at 102 A.
- O5. 34 A of motors on a 125 A breaker failed against 102 A. Up to 4 times, 136 A, for a motor of 100 A or less is MARGINAL now; 150 A still fails.
- O7. `feeder_is_tap` false with "not a tap" in the words was worked as a tap and failed. Now false wins, and the negated words are not a tap: 150 A on #1 passes at the next size up.
- With fault-current F3, the example's 450 A of motors in amps is also worked at 6 times: LP-2B moves from a clean pass at 85 percent to MARGINAL at 91.

**Confirming read, 2026-11-20.** Astra confirmed A1, A2, O1, O3, O4, O6, and O7 closed. Four more, all fixed:

- "120 V single-phase panel", phase 1, 12 kVA on 208 V passed at 57.69 A and 2.08 percent; at 120 V it is 100 A and 6.25. A single-phase board naming only the line-to-neutral voltage is refused with both ways out. A three-phase board with those words runs.
- 107 A of motors in amps on a 350 A breaker failed against 321 A, where the same motors as [75, 7.5] hp read MARGINAL against 395 A. The upper bound with an unknown largest motor is max(3 x 107, 107 + 300) = 407 A: MARGINAL, asking for horsepower. 450 A fails.
- "480 V three-phase panel serving line-to-neutral loads" on a three-phase board was refused. The line-to-neutral refusal applies only to a single-phase board.
- "Feeds lighting isolation transformer T-2" was refused. Up to three plain words may sit between the feed word and the transformer word, none of them a by-word.
- Last read. "Feeds lighting isolation transformer T-2 (480-208)" was refused for the 208. A voltage after a transformer word that a feed word excused describes that transformer, and runs.
- Last read. 107 A of motors in amps on a 450 A breaker failed, but the reason gave 321 A. It now gives the bound it was judged against: over the upper bound for motors whose sizes were not given, 107 + 300 = 407 A.

**City of Chicago, 2026-11-20.** On a run with `jurisdiction` "chicago" the feeder drop over 3 percent from the source FAILS, Chicago's code limit (215.2(A)(1)(b) as amended), where it was MARGINAL from 3 to 5; a busway gets Chicago's busway sentence and a main of 400 A or more its plans sentence. Each feeder's raceway words are checked against Chicago's wiring methods: one Chicago does not allow (ENT, LFNC) is refused; a limited one (PVC, RTRC, MC, AC) gets one warning and one answer line with Chicago's limits, and no verdict moves. Off a Chicago run nothing changes. The source also takes `chicago_main_is` and applies Chicago's service size and special service (408.11) to `main_amps` exactly as `contracts/fault-current.md` says, through the same code: a FAIL puts the main first among the boards with a problem, and the MARGINAL question puts it first among the boards marginal.
