# Input Contract: fault-current

This is the whole agreement for the fault current calculator: every input it takes, what each one has to agree with, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused, and so is a note, a comment, or a key that starts with an underscore.

Six reviews matched its arithmetic to a hundredth of a percent. Every unsafe finding came through an input that lowers the answer: a utility number nobody could check, a confirm flag that lifted every stop at once, a transformer size off by ten. This contract is built around one fact.

**Higher fault current is the safe side.** The interrupting check passes when the gear's rating is above the fault current, so anything that lowers the figure can turn a failure into a pass. Every default here leans high. The transformer's size and impedance, the two numbers everything else hangs on, are each checked against something physical. And one way through is always open: leave the utility figure off, and the transformer is worked on an infinite bus, the highest figure there is.

Two things lower the figure and cannot be checked by anything here: the length of a feeder and the size of its wire. The questions have them read back digit by digit, and the worksheet says so.

## What it covers, and what it does not

One transformer, or one bank of three, feeding alone, and one chain of feeders below it. It gives the bolted fault current at the secondary terminals and at the end of each feeder, a lower figure and a high figure at each point, and checks the high figure against the interrupting rating of the gear there.

Each board is worked as fed from the one before it. A board fed from a different board reads lower than it is here: run it as its own chain, or use one-line-study. Every point's answer line and worksheet step names the board it is fed from ("PP-2, fed from PP-1").

It does not do a tree of feeders (that is the one-line study), medium-voltage gear, arc flash energy, or breaker coordination. It does not count a second source: a closed tie, a second transformer in parallel, or a generator that can run in parallel roughly doubles the figure. The questions ask whether anything else can feed the bus, and every answer says it was worked for one source.

Said out loud on every worksheet, because each one moves the figure:

- Voltage is taken at nominal. A service running 5 percent high has 5 percent more fault current. The 10 percent taken off the impedance is what covers it.
- A current-limiting fuse upstream and the primary feeder's own impedance are not counted. Both would lower the figure.
- A wye-wye bank with a delta tertiary winding is not covered.

## Two figures at every point

- **The high figure** is what the interrupting check uses. Impedance taken 10 percent under the nameplate, wire cold at 25 C, motors feeding in.
- **The lower figure** is the nameplate impedance, wire warm at 75 C, no motors. It is there for the arc flash work, where a lower current can be the worse one.

## The inputs: the transformer

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `phase` | 1 or 3 | Yes | `core.phase_of` | |
| `transformer_kva` | One transformer's nameplate kVA, or the total of a bank of three | Yes | 3 to 5,000 | The main, the motors, and every feeder below it: see "The kVA doubt" |
| `secondary_volts` | Line to line | Yes | 120 to 600. Three-phase is 208 or more and goes through `core.line_to_line`, so 277 and 120 are refused | |
| `percent_impedance` | Off the nameplate, in percent | Yes, except with a secondary letter | 0.8 to 15. Under 0.8 is refused as a decimal | Over 8 percent, on three-phase or single-phase, is the impedance doubt: a slipped decimal, 12 for 1.2, cuts the figure by ten. At 8 and under, a tenth of it is under the 0.8 floor, so it cannot be a slipped decimal. The high figure always takes it 10 percent low and a step says so |
| `main_amps` | The ampere rating of the main breaker or main fuse on the secondary. With no single main, the bus rating of the gear | Yes | 15 to 10,000 | The kVA doubt |
| `chicago_main_is` | On a City of Chicago run only: "service disconnect", "service bus" (a service with no single main), or "below the service" (a transformer the building owns) | Asked in Chicago when `main_amps` is over 1,200 | Refused off a Chicago run, and in any other words | Chicago's service limits (408.11(J)) and special service (408.11(A), (B)) |

**Taken out, on purpose:** `connection`, `transformer_type`, `impedance_is_tested`, `x_r`, and `transformer_kva_confirmed`. Each one lowered the high figure or lifted a stop on somebody's say-so. Someone who called a 120/240 transformer "two-wire" dropped the largest fault on it, and someone who called a wye "delta" dropped the line-to-ground fault. So the calculator no longer asks:

- **Three-phase** is always worked with the line-to-ground fault of a grounded wye. On a true three-wire delta that fault does not exist, and the figure is a few percent heavy. A step says so.
- **Three-phase at 220 to 250 V** may be a high-leg delta. The line-to-neutral fault on a lighting winding is worked as a bound: 1.5 times the three-phase figure at each point.
- **Single-phase at 200 V or more** is worked as center-tapped, with its line-to-neutral fault. Under 200 V it is two-wire.

The impedance is always taken 10 percent low. The transformer's X/R always comes from the typical table.

## The inputs: the utility

A utility figure is never a must-have. With none, the primary is an infinite bus and a step says so. One form at a time; two forms together are refused.

| Input | What it is | How it is read | What it has to agree with |
| --- | --- | --- | --- |
| `utility_fault_mva` or `utility_fault_kva` | Short-circuit level at the primary | Over 0 | The floors below |
| `utility_fault_amps` with `utility_primary_volts` | Fault amps at the primary, and the primary voltage line to line | Amps over 0 to 200,000. Volts 100 to 600, or 2,000 to 38,000 | Both or neither. The floors below, and the primary voltage rules |
| `utility_secondary_fault_amps` | The utility letter's available fault current at the secondary: the three-phase figure, or the 240 V line-to-line figure on single-phase | 1,000 to 300,000. Under 1,000 is refused as kA | At least 7 times the transformer's full-load amps, or it is refused: a lower figure would mean over 15 percent impedance. See "A letter at the secondary" |
| `utility_x_r` | X/R off the letter | 3 to 50. Refused with no utility form | When not given: 15. With a secondary letter, the larger of this and the transformer's typical X/R |

**The floors.** A utility figure can only lower the fault current, so a figure too low to be real is refused, and the refusal says: leave it off and the calculator runs the transformer on an infinite bus, which is higher.

- A primary figure has to be at least 10 times the transformer's kVA. A weaker supply would sag about 6 percent at this transformer's full load.
- A utility figure given as amps at a primary voltage is held to exactly the same floor as the same figure in MVA: 10 times the transformer's kVA. There is no 10 MVA floor. 200 A at 12,470 V is 4.32 MVA and runs on a 75 kVA transformer.
- A secondary letter given with `percent_impedance` has to imply a utility at least 10 times the transformer's kVA.

**The utility doubt.** The floors catch a figure off by a thousand, kA typed for amps. They do not catch a dropped zero. So when the utility level, given or implied, is under 50 times the transformer's kVA, the calculator also works every point on the infinite bus. The doubt applies when a point's state on the utility figure is better than its state on the infinite bus (a pass against a MARGINAL or a FAIL, or a MARGINAL against a FAIL). Then the point is MARGINAL at best, the infinite-bus duty is shown beside it, and the reason ends: "This pass rests on the utility figure. Get it in writing from the utility, or from the study of the board that feeds this transformer, and keep it with the worksheet." A point whose state is the same either way has no doubt.

**The primary voltage.**

- 600 V and under, three-phase: it goes through `core.line_to_line`, so 277 is refused. Within 5 percent of the secondary voltage is refused on any phase: that is a secondary letter in the wrong place.
- 601 to 1,999 V is refused.
- Over 600 V, three-phase, and within 1 percent of the line-to-neutral voltage of a standard system (2,400, 4,800, 6,930, 7,200, 7,620, 7,970, 12,000, 13,200, 14,400, 19,920): it could be either. The lower figure uses it as given. The high figure works it as line to neutral, 1.732 times the utility level, and a step says so, adding: "If the utility's letter states MVA, give that. Do not work MVA out from these amps: that is the open question." Working MVA out by hand from the amps takes the lower answer to that very question. It can never pass the infinite-bus figure.

**A letter at the secondary.**

- The lower figure is the letter's, as given.
- With `percent_impedance`: the high figure is the larger of the letter and the utility the letter implies, put in series with 0.90 times the nameplate impedance. The letter is checked against the transformer's own infinite-bus figure on 0.90 times the nameplate impedance, and the step prints the ratio to two decimals against the 1.5 line. Up to 1.5 times that figure the letter is used with a warning when it is over: utilities write letters on their own minimum impedance, which runs up to about a third over the nameplate figure, so the warning says to ask what impedance it was written on and run at that. Over 1.5 times (this pack's own line: one unit of a bank of three reads about three times, a dropped zero ten) the letter is used and it is the kVA doubt: every pass reads MARGINAL with this reason: "The letter gives more than this transformer can deliver from any utility. Either the kVA or the impedance entered is not what is on the nameplate (a bank of three goes in at the bank's total kVA), or the letter was written for a different transformer. Read the nameplate again. If the nameplate stands, ask the utility which transformer the letter is for, and what impedance it was written on, and run at that."
- The main is switched off only when the letter rules out a bank three times the size: a transformer of three times the entered kVA at the same impedance would imply a utility under the 10 times floor for that letter. Otherwise the main is checked as if no letter were given, and when its doubt fires the reason says: "At this impedance a utility letter cannot tell one unit from a bank of three. Read the kVA off the nameplate again: a bank goes in at the bank's total." At a low impedance a letter at or under one unit's own figure can still come from a bank.
- The letter sets only the three-phase figure. The line-to-ground fault and the motors counted when none are given still come from the kVA, which is why a bank entered as one unit has to be caught here.
- Without `percent_impedance`: nothing can check the kVA against the letter, so the main check stays on, and its reason says "give the nameplate impedance so the letter can be checked against it". The three-phase figure is the letter's. The unbalanced fault is worked as a bound, with the transformer's own share taken as nothing: line to ground with no zero-sequence impedance in the transformer, which is 1.5 times the letter at the terminals, and on single-phase line to neutral with the whole source referred through the half winding, which is twice the letter at the terminals. Both fall off down the wire the way the worked faults do.
- On single-phase the letter is read as the 240 V line-to-line figure. If a letter gives one "maximum" and does not say which fault it is, the questions say to ask the utility. Read as line to line it leans high.

**Taken out, on purpose:** `utility_number_confirmed`. One flag lifted every utility stop at once, and the refusals invited it.

## The inputs: motors

| Input | What it is | How it is read | What it has to agree with |
| --- | --- | --- | --- |
| `motor_load_amps` | Full-load amps of the motors on this transformer | 0 to 1.5 times the transformer's full-load amps | One or the other, never both |
| `motors_hp` | Each motor's horsepower. Three-phase only | A list. Rows of the motor table, 1/2 through 200. Fractions are read: "1/2", "7-1/2", "7.5" | The motor table's voltage column for the secondary. The total is held to the same 1.5 times the transformer's full-load amps, and over that is refused: check the kVA |
| `motor_multiplier` | Times full-load that the motors feed in | 4 to 10. When not given: 4 | It can only raise the figure |

With neither motor input, the whole transformer full-load is counted as motors, a step says so, and the answer shows the duty with no motors beside it so they can see what hangs on that. Zero is theirs to say: no motors on this transformer. A motor of 50 hp or more in the list feeds in at 6 times, or their multiplier when that is larger. The motors are added in full to the high figure at every point. Motors given as `motor_load_amps` do not say how big they are, so they are worked both ways: the light end at 4 times (or their multiplier), the heavy end as motors of 50 hp or more, at 6 times. A point that passes at the light end and not at the heavy end is MARGINAL, and the reason asks for the motors as a list of horsepower. A FAIL comes only from the light end. With no motors, or motors too small to move the state, nothing changes. On a single-phase source no motor is 50 hp or more, so motors in amps are worked at the 4 times figure only.

## The inputs: the points

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `terminals_name` | Name for the point at the secondary terminals | No, "Terminals" | Words | |
| `terminals_rating`, `terminals_device_type` | The gear at the terminals | No | As on a segment | |
| `segments` | The feeders in order, each fed from the one before it | No | A list | Names are unique, and none may be "terminals", "transformer", or the name given to the terminals |
| segment `name` | The board at the end of that feeder | No, "Point n" | Words | |
| segment `run` | "busway", when that stretch is bus | No | Also "bus", "bused", "close coupled" | In place of the five wire inputs. It adds no impedance, which leans high, and a step says so |
| segment `length_ft` | One-way length | Yes, unless `run` | 0 to 5,000. Over 1,000 gets a warning | Single-phase counts it out and back. The question and the worksheet both say one-way |
| segment `material`, `size`, `sets` | The wire | Yes, unless `run` | `tables.mat`; a size in the impedance table; sets 1 to 20 | Two or more sets under 1/0 is a failed check. The kVA doubt. The chain doubt |
| segment `conduit` | The raceway | Yes, unless `run` | Any words | Only steel raceway takes the steel column: EMT, IMC, rigid, RMC, GRC, or the word steel. Everything else, any word at all, takes the PVC column, the lower impedance, and a step says so. "Rigid nonmetallic" and "rigid PVC" are not steel |
| segment `interrupting_rating` | The rating marked on the gear, in amps | No | 1,000 to 200,000, or to 300,000 for a fuse. Under 1,000 is refused as kA | A rating off the usual list gets a warning. A point with no rating is not checked, and the answer says how many points were checked out of how many |
| segment `device_type` | What the gear is | No | Molded case or insulated case; power circuit breaker, fused or unfused; fuse | See "Device words" |

**Device words.** Naming a device can only lower the duty from the unknown case, so the words are read narrowly.

- A fuse is a fuse only when the words say fuse or fusible and do not say non, not, or un: "non-fused", "non-fusible", "not fusible", and "unfused" are never a fuse.
- The unfused power breaker factor, the lowest one, is given only to "power circuit breaker" or "LVPCB", and only when the rating is 22,000 A or more. No power circuit breaker is sold under that. "Drawout" alone is a way of mounting, not a kind of breaker: many drawout breakers are insulated case. It is an unknown device.
- Any other words, "breaker", "power breaker", "disconnect", and brand names included, are an unknown device, never a refusal. An unknown device gets the larger of the molded case and fused power breaker factors.
- **Words that leave the rating in doubt.** A device whose words say it is series rated ("series", "series-rated", "series combination"; never "not series rated" or "non-series") does not pass clean on that rating: MARGINAL, since a series rating holds only for the listed pair of devices, and motors connected between the two are limited (believed to match 240.86). The reason asks for the device's own rating at this voltage, or the listed combination from the maker. When the words carry an interrupting figure (a kA or AIC number) that differs from `interrupting_rating`, or two of them, the check is MARGINAL and asks which is the device's rating at this voltage: a breaker marked 65 kA at 240 V may be 14 kA at 480 V (believed to match 110.9). One figure that agrees changes nothing. A figure tied to a voltage ("65 kA at 240 V", "AIC 14000 at 480V") is read with it. When the words give ratings at more than one voltage, the one that counts is chosen in this order: (1) the one at this system's line-to-line voltage, or a slash rating naming it ("480Y/277"); (2) if none, the one at the lowest stated voltage above the system's line-to-line voltage (a 600 V rating holds on 480 V); (3) if every stated voltage is under it (277 or 240 on 480, 120 on 208), none counts and the check is MARGINAL asking for the rating at the system voltage. The chosen figure is compared with `interrupting_rating`: when they agree, nothing more; when they differ, the check runs on the chosen figure and a step says so, and the reason says so, so 14,000 A at 480 V fails against 30,164 A; when the only figures are at another system's voltage, the check is MARGINAL asking for the rating at this voltage. The question asks for the device's own rating at this system's voltage, not a series rating.

## The kVA doubt

A transformer size off by ten puts every figure off by ten, and a bank of three entered as one unit puts it off by three. Three things on the job can show it.

- **The main.** A `main_amps` over 10 times the transformer's full-load amps is refused. Over 2.5 times is the kVA doubt, unless a secondary letter given with `percent_impedance` rules out a bank three times the size (see "A letter at the secondary"). A secondary main is sized near the transformer's full load, so a main three or four times it means the kVA is one unit of a bank, or short a zero.
- **The letter.** With the impedance, a letter over 1.5 times the transformer's own infinite-bus figure on 0.90 times the impedance. See "A letter at the secondary".
- **The wire.** A feeder whose 75 C ampacity is over 10 times the transformer's full-load amps is refused. Over 5 times is the kVA doubt, unless a secondary letter was given. A small transformer feeding a standard panel runs up to about 4 times, so the line sits above that.
- **The motors.** Motors over 1.5 times the transformer's full-load amps are refused, in amps or in horsepower.

## Doubt is MARGINAL, never a flag

In each of these, a check that would pass prints MARGINAL with the reason, a failed check stays failed, and nothing reads as a clean pass.

- **The kVA doubt**, above. The reason names the main, the feeder, or the letter, and the ratio, and what the figures would be if the kVA were three times and ten times larger; with a letter, the bank figure is worked at three times the kVA with the same letter. It says "Read the kVA off the nameplate again: a bank of three goes in at the bank's total." It sends them for a letter only when a letter can settle it: with no letter, the largest letter that rules out a bank of three at this kVA and impedance is worked (a bank at the same impedance would need a utility under its 10 times floor). If one unit on a utility of 50 times its kVA reads under that, the reason says "A utility letter for the secondary of X A or less settles it." If not, it says "At this impedance a utility letter cannot tell one unit from a bank of three." With a letter and the impedance it says the same, as above. With a letter and no impedance it says "Give the nameplate impedance so the letter can be checked against it." Every kVA doubt worked with the impedance ends with the way forward when they have seen the transformer: "If you have seen it is one transformer, show the engineer both three-phase high figures: X as entered, and Y if it were a bank of three." No input is added.
- **The impedance doubt**: over 8 percent, on three-phase or single-phase.
- **The chain bound**: a feeder with more ampacity than the feeder above it. That is ordinary when a long run was upsized for voltage drop. So the point at the end of the larger feeder, and each point below it, is also worked as fed from the transformer's terminals over its own feeder: the most it can see wherever it is really fed from, the gear at the terminals included. A long upsized run still passes clean on it, since its own length holds the figure down. If the point's state on that bound is the same as its state as entered, there is no doubt. If the bound is worse, the point is MARGINAL: "If this board is fed from X and not from Y it sees Z A. Check the one-line for which board feeds it." The points above it do not depend on that wire and are not touched. Two boards fed side by side and listed as a chain with the smaller one second cannot be told from a real chain: see "What it covers".
- **The utility doubt**, above.
- **A bound over the line.** The lighting-winding bound at 240 V three-phase and the letter-without-impedance bounds are upper limits, not worked faults. When a bound is the largest duty at a point and it is at or under 85 percent of the rating, the point passes clean. Over 85 percent it is MARGINAL, even past 100, and the reason says what would let the real figure be worked: the nameplate impedance for a letter bound, and for the 240 V bound "An engineer has to work the lighting winding. This bound is the most it can be." A worked fault over the rating is still a FAIL.

## How it works the numbers

Unchanged from the build six reviews matched, except where this page says so.

- **Full-load amps:** kVA x 1000 / (V x 1.732) three-phase, kVA x 1000 / V single-phase.
- **Transformer ohms:** base volts over the infinite-bus current, split into R and X at the typical X/R. Base volts are V / 1.732 three-phase and V single-phase. The high figure uses 0.90 times the nameplate impedance.
- **Typical X/R:** 3 at 75 kVA and under; 4 over 75 through 300; 6 over 300 through 750; 7 over 750 and under 1,500; 9 from 1,500 through 2,500; 12 over 2,500. The 76 to 300 row came down from 5: dry types that size run about 1 to 3, and at 5 a 112.5 kVA transformer failed a 10,000 A panel a careful engineer would call marginal.
- **Utility ohms**, in series: V squared / (utility kVA x 1000), split at the utility X/R.
- **Each feeder:** R and X per 1,000 ft times length, divided by sets, times 2 on single-phase. R at 75 C for the lower figure and 25 C for the high one.
- **Motors:** multiplier times motor amps, added to the high figure at every point.
- **Line to ground, three-phase outside 220 to 250 V:** 3 x base volts / |2 x Z1 + Z0|, where Z1 is utility plus transformer plus feeders and Z0 is the transformer times 0.85 on the high figure, or 1.0 on the lower, plus the feeders.
- **Line to neutral, single-phase at 200 V or more:** half the voltage over the half-winding source, which is the transformer's R times 1.5 and X times 1.2, plus the utility, all divided by 4, plus the wire out and back. That is 0.375 R and 0.30 X of the full winding's ohms, the IEEE 242 table's 0.75 R and 0.6 X on the half winding's own base (half the voltage, half the kVA, so half the base ohms) for 100 kVA and under. At 167 kVA and over the same table gives 1.0 X on the half winding's base, 0.50 X of the full winding: that is the light end, worked beside the 0.30 X heavy end (an interlaced winding). A clean pass needs the heavy end under the line; a FAIL needs the light end over the rating; between is MARGINAL, and the transformer maker's half-winding impedance clears it. Under 167 kVA there is one figure.
- **X/R and the multiplying factor:** each fault has its own X/R and its own factor against the X/R the device was tested at. A bound uses the X/R of the three-phase path it was built from, except the letter bounds, which use their own. The duty is the high figure times the factor, and the largest duty is the one checked.
- **The check:** at or under 85 percent of the rating passes. Over 85 and up to 100 is MARGINAL. Over the rating FAILS.

## What every answer says

- The high and lower figure at each point for every fault worked, the three-phase one and the unbalanced one, and which governs there.
- How many points were checked against a rating, out of how many. It never says "none over their rating" while a point failed or went unchecked.
- What leaned high, in one line: the impedance, the cold wire, the motors, the infinite bus when no utility figure was given.
- What is not counted: a second source, a voltage above nominal, a current-limiting fuse upstream.
- With a letter, the lower figure is "from the utility's letter", not "nameplate impedance".
- Length is one-way.
- At every point, the board it is fed from. Where a chain bound reads worse, the duty if fed from higher up.

## What the questions ask

Every must-have with its unit, and besides those: one transformer or a bank of three, and if a bank, the total; whether anything else can feed this bus; whether each board is fed from the one before it; whether a stretch is busway. The kVA, the impedance, and every length are read back digit by digit before anything runs. If they have no utility letter it is left off, never invented.

## Hand cases the calculator has to hit

Worked in a script that does not import the calculator.

The **example**: three-phase, 1,500 kVA, 480 V, 5.75 percent, `main_amps` 2,000, `motor_load_amps` 400, `terminals_rating` 65,000. MDP: 380 ft, four sets of 600 kcmil copper in steel, rated 65,000. PP-1: 40 ft, 3/0 copper in steel, rated 22,000. LP-1: 60 ft, #1 copper in steel, rated 10,000. No device types.

Full-load 1,804.2 A. Infinite bus 31,378 A lower and 34,864 A high. Typical X/R 9.

| # | Job | Answer |
| --- | --- | --- |
| 1 | The example | Terminals: three-phase 31,378 lower, 36,464 high; line to ground high 38,299; duty 38,299 x 1.133 = 43,384 A, 67 percent of 65,000, passes. MDP: 20,151 and 23,274; line to ground 23,964, 37 percent, passes. PP-1: 16,559 and 19,419; line to ground 19,871, 90 percent of 22,000, MARGINAL. LP-1: 11,180 and 13,912; line to ground 14,101, 141 percent of 10,000, FAIL. Four of four points checked |
| 2 | The example with no motor input, down to MDP | Motors 4 x 1,804.2 = 7,217 A, and a step says the whole transformer was counted. Terminals line to ground high 43,916, duty 49,746, 77 percent. MDP 29,581. The answer shows the no-motor duty beside it: 41,571 |
| 3 | The example with `motor_load_amps` 0, down to MDP | Terminals line to ground high 36,699, duty 41,571. MDP 22,364 |
| 4 | The example with `utility_fault_mva` 150, down to MDP | 100 times the kVA, so no utility doubt. Terminals: three-phase 26,732 lower, 30,822 high; line to ground high 33,920, X/R 9.45, duty 38,748, 60 percent. MDP line to ground 22,277 |
| 5 | The example with `utility_fault_amps` 6,945 and `utility_primary_volts` 12,470 | 1.732 x 12.47 x 6,945 = 150,003 kVA. The same figures as case 4, within an amp |
| 6 | The example with `utility_fault_amps` 4,000 and `utility_primary_volts` 7,200. Then 2,500 A at 6,930 V | 7,200 V on three-phase could be line to neutral. Lower figure on 49,883 kVA as given: 20,608 A. High figure on 86,400 kVA: three-phase 27,711, line to ground 31,310, duty 35,948. A step says so. 6,930 V is read the same way: 30,008 kVA as given, 51,975 kVA for the high figure |
| 7 | 75 kVA, 480 to 208 V, 4.5 percent, `main_amps` 225, `motor_load_amps` 0, `utility_fault_amps` 14,000 at `utility_primary_volts` 480. LP-2: 25 ft of 4/0 copper in steel, molded case rated 10,000 | Primary full-load 90.2 A, so the floor is 902 A. Utility 11,639 kVA, 155 times. Terminals three-phase 4,061 lower, 4,452 high. LP-2: line to ground high 4,580, X/R 2.92, duty 5,281 A, 53 percent, passes. With no utility figure it is 5,038 and 5,674 |
| 8 | Case 7 with `utility_fault_amps` 300 | Refused: under 902 A, 10 times the primary full-load. Leave it off and it runs higher |
| 9 | Case 7 with `utility_primary_volts` 277, then 208 | Both refused: 277 is a line-to-neutral voltage, and 208 is the secondary |
| 10 | The example with `utility_secondary_fault_amps` 28,000, down to MDP | 7 times full-load is 12,630 A, so it runs. Implied utility 216 MVA, 144 times. Lower figure 28,000, from the letter. High figure on the implied utility and 0.90 times the impedance: three-phase 32,347, line to ground 35,146, X/R 9.32, duty 40,054, 62 percent. MDP line to ground 22,766 |
| 11 | Case 10 with no `percent_impedance`, all four points | Three-phase 28,000 and 29,600 at the terminals. Line-to-ground bound 43,600 high, duty 53,208, 82 percent of 65,000: passes clean. MDP bound 25,898, 40 percent, passes. PP-1: three-phase 17,578, bound 21,163, 96 percent of 22,000, MARGINAL, and the reason says the impedance would let the real figure be worked. LP-1: three-phase 13,151, 132 percent, FAIL |
| 12 | Case 11 with the terminals rated 42,000 | The bound is 127 percent and the worked three-phase duty is 86 percent: MARGINAL |
| 13 | The example with `utility_secondary_fault_amps` 4,600. Then with 33,000 | 4,600 is refused: under 12,630 A. 33,000 is between the nameplate figure and the high one: lower 33,000, high figures the example's, and no warning |
| 14 | The example with `utility_fault_mva` 5, then 12, then 15 with the terminals rated 42,000 | 5 and 12 are refused: both are under 10 times the 1,500 kVA transformer (3.3 and 8.0 times). A figure in MVA names no voltage, so the 10 MVA floor is not applied. 15 runs at 10 times: duty 20,291, 48 percent with the utility figure, against 43,384, 103 percent, on the infinite bus. MARGINAL, the utility doubt, with both shown, and the reason ends with "This pass rests on the utility figure" |
| 15 | Single-phase, 167 kVA, 240 V, 1.8 percent, `main_amps` 600, `motor_load_amps` 0. Panel A: 50 ft of 4/0 aluminum in PVC, molded case rated 22,000 | Full-load 695.8 A, typical X/R 4. Terminals: line to line 38,657 lower, 42,953 high; line to neutral 63,389 and 70,432. Panel A: line to line high 17,653, line to neutral 11,376; duty 17,653, 80 percent, passes. The 50 ft is counted out and back |
| 16 | Case 15 with `utility_secondary_fault_amps` 20,000 | Implied utility 9.9 MVA, 60 times the kVA: it runs with no doubt. Terminals line to line 20,000 lower, 21,175 high; line to neutral high 38,341. Panel A line to line high 13,095, 60 percent |
| 17 | Case 16 with no `percent_impedance`, and the terminals a molded case rated 42,000 | Line-to-neutral bound 40,000 at the terminals, duty 47,450, 113 percent, against a worked line-to-line duty of 56 percent: MARGINAL. Panel A: line to line 12,977 governs, 59 percent, passes |
| 18 | 150 kVA, 480 V, 5.75 percent, `motor_load_amps` 0. MDP: 380 ft, four sets of 600 copper in steel, rated 65,000. With `main_amps` 200, then 2,000 | Full-load 180.4 A. With 200: the main is fine, the four sets carry 1,680 A, 9.3 times: it runs, MDP line to ground high 3,446 A, and the check is MARGINAL with the kVA doubt. With 2,000: refused, the main is 11 times the full-load |
| 19 | Three-phase, 167 kVA, 208 V, 2.0 percent, `main_amps` 1,600, `motor_load_amps` 0. MSB: 30 ft, two sets of 350 copper in PVC, rated 42,000 | One unit of a bank entered as the bank. Full-load 463.5 A, and the main is 3.5 times it: MSB line to ground high 23,373, 56 percent, MARGINAL with the kVA doubt, and the reason gives the figures at three times the kVA |
| 20 | The example with MDP given as `run` "busway" | MDP has the terminals' figures: 36,464 and 38,299, duty 43,384. PP-1: three-phase high 27,781, line to ground 28,773, 131 percent of 22,000, FAIL. A step says the bus adds no impedance |
| 21 | The example with PP-1's `conduit` "rigid nonmetallic", "MC cable", or "tray" | Each takes the PVC column. PP-1 three-phase 16,963 and 19,887, line to ground 20,362, 93 percent, MARGINAL. A step names the column |
| 22 | The example's terminals rated 42,000, with `terminals_device_type` not given, "molded case", "fuse", "power circuit breaker", "fused power breaker", "breaker", "power breaker", "non-fused disconnect", "non-fusible safety switch", and "drawout breaker" | Not given, "breaker", "power breaker", both non-fused switches, and "drawout breaker": factor 1.133, duty 43,384, 103 percent, FAIL. Molded case and fuse: 1.117, 42,781, 102 percent, FAIL. Power circuit breaker: 1.061, 40,639, 97 percent, MARGINAL. Fused power breaker: 1.133, FAIL. A "power circuit breaker" rated 10,000 is an unknown device |
| 23 | The example with `motors_hp` 50, 25, and "7-1/2". Then with three 200 hp motors on a 150 kVA transformer | 65 A at 6 times and 34 + 11 A at 4 times: 570 A of motor current. Terminals line to ground high 37,269, duty 42,217. The three 200 hp motors are 720 A against 180.4 A of full-load: refused, check the kVA |
| 24 | The example with `motor_multiplier` 6 | Motors 2,400 A. Terminals line to ground high 39,099, duty 44,290. A multiplier of 3 is refused |
| 25 | 300 kVA, 240 V, three-phase, 4.0 percent, `main_amps` 800, `motor_load_amps` 0, terminals molded case. Rated 42,000, then 22,000 | Typical X/R 4. Three-phase 18,042 lower, 20,047 high. Lighting-winding bound 30,070. On 42,000 the bound is 72 percent: passes clean. On 22,000 the bound is 137 percent and the worked duty 91 percent: MARGINAL |
| 26 | Single-phase, 50 kVA, 240 V, `percent_impedance` 12, `main_amps` 200, `motor_load_amps` 0, terminals molded case rated 10,000 | Runs. Line to neutral high 3,128, duty 3,417, 34 percent, and the check is MARGINAL with the impedance doubt: at 1.2 percent the figure is ten times this |
| 27 | The example with PP-2 added below PP-1: 50 ft of 600 copper in steel, rated 22,000 | PP-2's feeder carries more than the 3/0 above it, so it is worked again as fed from the terminals over its own 50 ft of 600. As entered: line to ground high 17,183, 78 percent. On the bound: 29,563, 134 percent. Worse, so PP-2 is MARGINAL: "If this board is fed from Terminals and not from PP-1 it sees 29,563 A". The terminals and MDP are above it and pass clean, at 67 and 37 percent. PP-1 is MARGINAL at 90 percent on its own figures. LP-1 is not in this job |
| 28 | 112.5 kVA, 480 to 208 V, 4.5 percent, `main_amps` 400, `motor_load_amps` 0. DP: 20 ft of 600 copper in steel, molded case rated 10,000 | Typical X/R 4. DP line to ground high 7,586, X/R 3.82, factor 1.238, duty 9,392, 94 percent: MARGINAL |
| 29 | Any of `connection`, `utility_number_confirmed`, `transformer_kva_confirmed`, `impedance_is_tested`, `x_r`, `transformer_type` | Each refused as an input it does not take, with one line on why it was taken out |
| 30 | `secondary_volts` "480Y/277", 277 on three-phase, `interrupting_rating` 22, `percent_impedance` 0.0575, `transformer_kva` 1.5, no `main_amps` | Each refused, with what to give |
| 31 | The example with the rating left off PP-1 | Three of four points checked, and the answer says PP-1 was not checked |
| 32 | The example with `utility_fault_mva` and `utility_secondary_fault_amps` both, or `utility_x_r` with no utility form, or a board named "terminals" | Refused, and says which to give |
| 33 | A bank of three 500 kVA units entered as 500 kVA: 480 V, 5.75 percent, `main_amps` 2,000, letter 27,000, no motor input, terminals "SWBD", molded case rated 42,000 | Full-load 601.4 A. Its own infinite bus on 0.90 times 5.75 percent is 11,621 A, and the letter is over it: the kVA doubt. Motors 4 x 601.4 = 2,406. Three-phase high 29,406, at the letter's X/R 15; duty 34,882, 83 percent: MARGINAL with the letter reason, and the main reason too: a 1,500 kVA bank at 5.75 percent is not ruled out by the letter. Entered as 1,500 kVA it fails, 107 percent |
| 34 | Case 33 with no `percent_impedance` and a letter of 20,000, rated 50,000 | The main is 3.3 times the 601.4 A full-load: the kVA doubt stays on with a letter and no impedance. Line-to-ground bound duty 38,441, 77 percent; worked three-phase duty 53 percent. MARGINAL, and the reason says to give the nameplate impedance so the letter can be checked against it |
| 35 | Single-phase, 50 kVA, 240 V, 4.5 percent, `main_amps` 225, `motor_load_amps` 0. LP-S: 15 ft of 4/0 copper in EMT, molded case rated 10,000 | 4.5 percent is under the 8 percent line: no impedance doubt. Line to line 4,936, line to neutral 7,304; duty 7,703, 77 percent, passes clean |
| 36 | 1,000 kVA, 480 V, 5.75 percent, `main_amps` 1,600, `motor_load_amps` 200. DP: 50 ft of 1/0 copper in EMT, molded case rated 35,000. Remote panel: 400 ft of 2/0 copper in EMT, molded case rated 14,000 | The 2/0 carries more than the 1/0 above it: worked again as fed from the terminals over its own feeder. As entered, line to ground 5,965, 43 percent. On the bound 6,564, 47 percent. The same state, so it passes clean |
| 37 | 75 kVA, 208 V, 4.5 percent, `main_amps` 250, `motor_load_amps` 0, `utility_fault_mva` 5. LP-2: 25 ft of 4/0 copper in EMT, molded case rated 10,000 | 5,000 kVA is 67 times the kVA: over the 10 times floor, no 10 MVA floor in MVA, no utility doubt. LP-2 line to ground 4,083, duty 4,857, 49 percent, passes |
| 38 | 5,000 kVA, 480 V, 5.75 percent, `main_amps` 8,000, `motor_load_amps` 2,000, terminals a power circuit breaker rated 100,000 | Runs: the main is 1.3 times the 6,014.1 A full-load. Line to ground 130,330, duty 144,719, 145 percent, FAIL |
| 39 | The example with the terminals rated 100,000 and a letter of 52,000, then 53,000 | 52,000 is 1.49 times the 34,864 A figure: a warning, the letter used, duty 65,412 A, 65 percent, passes. 53,000 is 1.52 times: the kVA doubt, duty 66,632 A, 67 percent, MARGINAL |
| 40 | Three 167 kVA units at 2.0 percent entered as 167 kVA: 208 V, `main_amps` 1,600, letter 25,500, `motor_load_amps` 0, terminals "MSB", molded case rated 35,000 | The letter is under one unit's own figure, but a 501 kVA bank would imply a 14,507 kVA utility, over its 10 times floor of 5,010, so the letter does not rule out the bank. The main is checked: 1,600 A is 3.45 times the 463.5 A full-load, the kVA doubt, MARGINAL at 77 percent, "At this impedance a utility letter cannot tell one unit from a bank of three". Entered as 501 kVA it fails, 111 percent |
| 41 | The example's first two feeders and PP-2 (50 ft of 600, molded case rated 25,000) below PP-1 | Worked from the terminals over its own feeder: 29,540 A, 118 percent. As entered 69 percent: MARGINAL. A far panel on a long upsized run stays clean: 350 ft of 2/0 to a 14,000 A shop panel, 8,511 A, 61 percent on the bound |
| 42 | The example's terminals with device words "molded case 35 kA at 480 V, 25 kA at 600 V" rated 35,000, then "65 kA at 240 V", "AIC 65000 at 240V, AIC 14000 at 480V", "65 kA at 277 V", "65 kA at 480Y/277 V", and "65 kA at 600 V" rated 65,000 (1,000 kVA, 480 V, 5.75 percent, 200 A of motors) | The 480 V rating counts and agrees: 27,115 A, 77 percent, passes. 240 V alone: MARGINAL. 14,000 A at 480 V counts: 30,164 A, FAIL. 277 V alone: MARGINAL. 480Y/277 and 600 V alone: 42 percent, pass |

## Review record

One independent review on 2026-11-19 (Opus 5.5, extra-high effort) worked all 26 of the first contract's hand cases and 17 jobs of its own in a script that does not use the calculator's formulas, and matched within half a percent, the calculator the higher. The math was right. The first contract let four kinds of slip produce a clean pass on gear that should fail, and it leaned too heavy in four places. This page is the revision.

Leaned low, now closed:

- A bank of three single-phase transformers entered as one unit's kVA. The questions ask, and the main's ampere rating shows it. (With a letter at the secondary the main was switched off; the second read closed that.)
- A dropped zero in the kVA with no wire below to show it: busway, close-coupled gear, or the terminals alone. The main covers that, and motors in horsepower are held to the same cap as motors in amps.
- A slipped decimal in the impedance. Over 8 percent is now a doubt.
- A 120/240 transformer called "two-wire", and a wye called "delta". The connection is no longer asked.
- A "non-fusible" switch read as a fuse, and a "power breaker" given the lowest factor at a rating no power circuit breaker has.
- Two boards fed side by side and listed as a chain, larger board second. The smaller board second cannot be caught: see "What it covers".
- A utility figure short a zero. Under 50 times the kVA the infinite-bus duty now stands beside it.
- A letter at the secondary dropped the 10 percent impedance allowance. The 12,000Y/6,930 system was missing from the voltage list. Large motors fed in at 4 times.

Leaned too heavy, now eased:

- A letter with no impedance, and any 240 V delta, made every check MARGINAL however low. Each is now a worked bound that passes clean when it is under the line.
- The typical X/R for 76 to 300 kVA was 5 and is 4.
- The 10 MVA floor was applied to every secondary letter.

Ruled on and kept:

- The impedance is taken 10 percent low on every transformer. On a customer's liquid-filled unit with a test report that is margin on margin; it also stands in for a service running 5 percent high.
- Counting the whole transformer as motors when none are given. The answer now shows the no-motor duty beside it.
- A single-phase letter is read as line to line. Asking which fault the letter gives was not added as an input; the questions say to ask the utility.
- The typical X/R for 1,500 kVA and up stays at 9 and 12. The reviewer thought newer liquid units may run a little higher and was not firm; the effect is 4 percent or less.

**Second read, 2026-11-19.** A second independent reader worked 19 hand cases and 37 jobs of its own in a script that does not use the calculator, and matched to the amp. Eleven findings, each ruled on:

1. A bank entered as one unit with a letter at the secondary passed gear that fails. Fixed: with the impedance, a letter over 1.5 times the transformer's own infinite bus on 0.90 times the impedance is the kVA doubt (cases 33 and 39); from 1.0 to 1.5 times it is a warning and the main is still checked; with no impedance, the main check stays on (case 34).
2. Side-by-side boards listed as a chain, smaller board second. Cannot be detected. Now said out loud in "What it covers", and every point names the board it is fed from.
3. The single-phase impedance doubt at 4 percent could not be a slipped decimal. Fixed: 8 percent on both (case 35).
4. The utility doubt on a building bus. Kept: it marks a pass that rests on the utility figure. Its reason now says how to settle it, and the rule says how it is built.
5. The kVA doubt from the main named no way out. Fixed: it names the nameplate and the letter.
6. The chain doubt marked a real chain with a feeder upsized for drop. Fixed: worked as a bound (cases 27, 36, and 41). The first build took the nearest board whose feeder carries at least as much, a follow-up took the first board in the chain, and the closing check took it to the terminals.
7. The 10 MVA floor was applied to figures with no voltage. Fixed: only a primary given in amps over 600 V (cases 14 and 37).
8. "Drawout" got the lowest factor. Fixed: it is an unknown device (case 22).
9. 13,200 V on the could-be-line-to-neutral list. Kept, since 13,200Y/7,620 and 22,860Y/13,200 are both real; the step now says an MVA figure ends the question.
10. The main stopped at 6,000 A. Fixed: 15 to 10,000 (case 38).
11. The 240 V bound pointed to a figure no input takes. Fixed: an engineer works the lighting winding.

**Closing check, 2026-11-19.** The second reader confirmed every earlier finding closed or acceptably kept, and found two ways a bad job still passed clean, and wording:

- N1. A low-impedance bank entered as one unit, with a letter at or under the unit's own figure, passed clean (77 percent where the bank fails at 111). Fixed: the main is switched off only when the letter rules out a bank three times the size, and its reason says what a letter cannot do here (case 40). The first read's 150 kVA pad-mount with a letter (W1) now reads MARGINAL with the main doubt; J1, F13, and F10 do not change.
- N2. The bound started at the first board, not at the gear on the transformer. Fixed in the shared code, for both calculators: the bound is taken from the terminals at every depth (cases 27, 36, and 41).
- N3. "Give the utility figure in MVA" invited working MVA out from the amps, which answers the open question on the low side. Fixed: give MVA only when the letter states it.
- N4. The letter doubt now asks what impedance the letter was written on, as the warning does.
- N5. The letter ratio prints to two decimals, and the step compares it against the 1.5 line.

**Second closing check, 2026-11-19.** The reader confirmed N1 to N5 closed; its scan found no bank that passes clean, and six ordinary jobs came out right.

- P1. The kVA doubt's words sent them for a letter that could not settle it, and the bank figure with a letter ignored the letter. Fixed: the text names the largest letter that settles it, or says no letter can (O10 at 2.0 percent reads "cannot tell"; the example at 5.75 percent reads "34,366 A or less"), the bank figure is worked with the same letter (W1: 20,883 A at MSB), and it ends with both figures to show the engineer.
- P2. Kept: a bank entered as one unit with a letter written for one unit takes two mistakes at once, the kVA and the letter. The questions ask whether the letter names this transformer.
- P3. A missing period in the primary-voltage rules.

**Outside review by GPT-6 Astra, 2026-11-20.** Five findings, all fixed:

- F1. A series-rated device passed clean on its series rating (27,115 A, 42 percent of 65,000). Now MARGINAL, asking for its own rating at this voltage or the listed combination; the question says the same.
- F2. "65 kA at 240 V, 14 kA at 480 V" passed clean against 65,000. Now MARGINAL, asking which figure is the device's at this voltage.
- F3. 1,988 A of motors in amps passed at 14,333 A (80 percent) where the same motors in horsepower fail at 18,173 A. Now worked at 6 times too: 18,309 A, 102 percent, MARGINAL, asking for horsepower. The one-line study takes the same rule through the shared source.
- F4. 167 kVA, 240 V, 2 percent on 50,000: heavy end 63,389 A, light end 1.5 x 38,657 = 57,986 A. Astra's "about 52,200" is 1.5 times the nameplate line-to-line figure, not the high one. Both over 50,000, so it stays FAIL; rated 60,000 it is MARGINAL (106 against 97 percent).
- F5. 200 A at 12,470 V on 75 kVA was refused under the 10 MVA floor. Now runs at 5,143 A, 51 percent, the same as 4.32 MVA.

**Confirming read, 2026-11-20.** Astra confirmed F1, F3, and F5 closed. Four more, all fixed:

- A rating tied to a voltage. "65 kA at 240 V" passed clean against 65,000; now MARGINAL asking for the rating at this voltage. "AIC 65000 at 240V, AIC 14000 at 480V" passed; now checked against 14,000 A: 30,164 A, 215 percent, FAIL (the molded case test X/R at 14,000 is 3.18, so the duty is not the 27,115 A at 65,000).
- The half-winding light end. The earlier 1.5 times light end was the same model as the heavy end. The IEEE 242 table's multipliers are on the half winding's own base, which is half the full winding's ohms: 0.6 X and 0.75 R are the calculator's 0.30 X and 0.375 R, and the 167 kVA and over row, 1.0 X, is 0.50 X. 167 kVA, 240 V, 2 percent on 50,000: 63,389 A heavy, 39,887 A light (80 percent), MARGINAL where it failed. 250 kVA at 3 percent: 63,262 A against 39,808 A, MARGINAL.
- "Not series rated" read as series rated. Now no doubt.
- On a single-phase source the motors-in-amps doubt asked for horsepower, which is refused there. Single-phase motors in amps are worked at 4 times only, with no heavy end.
- Last read. "Molded case 65 kA at 277 V" on a 480 V job passed clean: the device check read 277 as this system's. For an interrupting rating only the line-to-line voltage counts: a rating at the system voltage or higher, or a slash rating naming the system ("480Y/277"), counts; one at a lower voltage (277 or 240 on 480, 120 on 208) is MARGINAL asking for the rating at the system voltage. The one-line study's voltage family for board words is unchanged.
- Fifth read. "Molded case 35 kA at 480 V, 25 kA at 600 V" rated 35,000 on 480 V failed against 25,000 A. The rating that counts is now chosen in order (the system's voltage, then the lowest above it, then MARGINAL): it passes at 77 percent (case 42). The earlier five inputs keep their results.

**City of Chicago, 2026-11-20.** On a run with `jurisdiction` "chicago" a busway gets Chicago's busway sentence (368.12(F), added by Chicago). Nothing in Chicago's amendments changes the fault arithmetic, 110.9, or 240.86. Each feeder's raceway words are checked against Chicago's wiring methods: one Chicago does not allow (ENT, LFNC) is refused; a limited one (PVC, RTRC, MC, AC) gets one warning and one answer line with Chicago's limits, and no verdict moves. Off a Chicago run nothing changes. Chicago's 408.11, added 2026-11-20: Chicago limits a service to 4,000 A and one service disconnect to 3,000 A, and a service over 1,200 A is a special service, whose drawings the utility stamps with the available fault current; that stamped figure is the one to use. Nothing in the inputs tells whether the secondary main is the service disconnect (the utility's transformer) or below the service (a transformer the building owns), so on a Chicago run with `main_amps` over 1,200 it is asked, `chicago_main_is`. "service disconnect": over 3,000 A FAILS "Chicago service size". "service bus": over 4,000 A FAILS, and the answer says to check the 3,000 A per disconnect and 5,000 A sum. Either one over 1,200 A adds the special service sentence, and with no utility figure says to give the stamped one. "below the service": no check, and the answer says the limits apply at the service. Not given: over 3,000 A is MARGINAL on "Chicago service size" and the result leads with the question; over 1,200 A up to 3,000 A the special service words are said as "if this main is the service", with the question, and no verdict moves. No fault figure changes.
