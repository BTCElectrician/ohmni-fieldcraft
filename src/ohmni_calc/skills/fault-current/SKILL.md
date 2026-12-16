---
name: ohmni-fault-current
description: Work out available fault current with an electrician at one transformer's secondary (or one bank of three) and at the end of each feeder below it, single-phase or three-phase, and compare each figure to the interrupting rating on the gear there, by running the Ohmni fault-current calculator and showing the worksheet and a one-line picture. Use when they ask about available fault current, AIC or kAIC, whether a panel's rating is enough for the fault at that point, or what the short-circuit number is at a board.
---

# Fault current

## What it answers

How many amps a bolted fault can pull at the transformer's secondary terminals and at the end of each feeder, and where that figure lands against the interrupting rating on the gear at each point. Every point gets two figures for every fault worked there. The high figure is the one every check uses. The lower figure is there for the arc flash work, where a lower current can be the worse one.

Higher fault current is the side to lean to here. The check passes when the gear's rating is above the fault, so anything that lowers the figure can turn a failure into a pass. The study includes estimates that can move the result in either direction. The transformer's size and impedance are each checked against something physical. The length of a feeder and the size of its wire lower the figure too, and nothing can check them, so they get read back digit by digit.

The calculator is built to `contracts/fault-current.md`. That page is the whole list of what it takes. There is no input for the connection, the transformer type, a tested impedance, the transformer's X/R, or any confirm flag. Those inputs were taken out, because each one could lower the figure or lift a stop on somebody's say-so. Do not ask how the transformer is connected:

- Three-phase is always worked with the line-to-ground fault of a grounded wye. On a true three-wire delta that fault is not there, and the figure is a few percent heavy.
- Three-phase at 220 to 250 V may be a high-leg delta. The line-to-neutral fault on a lighting winding is worked as a bound, 1.5 times the three-phase figure.
- Single-phase at 200 V or more is worked as 120/240 center-tapped, with its line-to-neutral fault. At 167 kVA and over that fault has two ends, since it depends on the winding: 0.30 X of the full winding is the heavy end (an interlaced winding) and 0.50 X, the published figure for those sizes, is the light end. Under 167 kVA there is one figure. Under 200 V it is two-wire.

It covers one transformer, or one bank of three, feeding alone, and one chain of feeders below it, 600 V and under. Each board is worked as fed from the one before it. A board fed from a different board reads lower than it is here: run it as its own chain, or use one-line-study. Every point names the board it is fed from, so read that back to them. It does not count a second source: a closed tie, a second transformer in parallel, or a generator that can run in parallel roughly doubles the figure. A tree of feeders is the one-line study. It does not do medium-voltage gear, arc flash energy, or breaker coordination.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they've got. Take it the way they say it: "Fifteen hundred kVA, 480, three-phase, 5.75 percent, 2000 amp main, four sets of 600s, 380 feet to the MDP."
2. Ask only for what's missing, one or two things at a time:
   - **Single-phase or three-phase.** Always ask.
   - **One transformer, or a bank of three single-phase units?** For a bank, the kVA is the total of all three. A bank entered as one unit puts every figure about three times low.
   - **Transformer kVA off the nameplate, in kVA.** 3 to 5,000. If the nameplate shows MVA, ask them to read you the number as kVA; don't convert it yourself. Read it back digit by digit: 150 and 1500 sound alike, and a dropped zero puts every figure about ten times low.
   - **Secondary voltage, in volts, line to line.** 120 to 600. Three-phase is 208, 240, 480, or 600. 277 or 120 on three-phase is a line-to-neutral voltage and gets refused. "480Y/277" is two voltages; give the larger, 480.
   - **Percent impedance off the nameplate, in percent**, like 5.75. Read it back digit by digit with the decimal point. 0.8 to 15. 0.0575 is a decimal and gets refused. The high figure always takes it 10 percent low. Do not ask whether it was tested, and do not ask dry or liquid.
   - **The main (`main_amps`), in amps:** the ampere rating of the main breaker or main fuse on the secondary, or with no single main, the bus rating of the gear. 15 to 10,000. A secondary main is sized near the transformer's full load, so this is what shows a bank entered as one unit, or a kVA short a zero.
   - **Can anything else feed this bus?** A tie that can close, a second transformer, a generator that runs in parallel. If so, tell them this works one source only, and the real figure can be about double.
   - **A utility letter, if they have one.** If they have none, leave it off. Never make one up. With no utility figure the transformer is worked on an infinite bus, the highest figure there is. If they have the letter, put the figure in the input that matches its unit. One form only:
     - `utility_fault_mva` or `utility_fault_kva`: the short-circuit level at the primary.
     - `utility_fault_amps` with `utility_primary_volts`: fault amps at the primary and the primary voltage in volts, line to line. Volts 100 to 600, or 2,000 to 38,000.
     - `utility_secondary_fault_amps`: the available fault current at this transformer's secondary, in amps. Ask whether the letter names this transformer. Get the nameplate impedance too: with it, the letter is checked against the transformer.
     - Read them the three-phase maximum figure, not the line-to-ground one. On single-phase, the 240 V line-to-line figure. If the letter gives one maximum and doesn't say which fault it is, ask the utility.
     - `utility_x_r`, if the letter gives one: 3 to 50. Left off, it is 15.
   - **The motors on this transformer.** Full-load amps (`motor_load_amps`) or each motor's horsepower as a list (`motors_hp`, three-phase only, like [50, 25, "7-1/2"]). One or the other, and either way no more than 1.5 times the transformer's full-load. A motor of 50 hp or more feeds in at 6 times. Prefer the list of horsepower: motors given as amps do not say how big they are, so they are worked both ways, at 4 times and at 6 times as motors of 50 hp or more, and a point that passes at 4 times but not at 6 times is MARGINAL asking for the motors as a list of hp. On single-phase motors in amps are worked at 4 times only. Ask for the list. If they don't know, leave it off: the whole transformer full-load is counted as motors, which runs high, and the answer shows the duty with no motors beside it. If there are none, they say 0 amps. A motor multiplier (`motor_multiplier`, 4 to 10) only if they know their motors feed more than 4 times.
   - **The feeders in order from the transformer.** Ask whether each board is fed from the one before it. Two boards fed side by side from one board are two chains: run each one on its own. For each feeder: the name of the board at the end, the length in feet **one way**, from the board above to this one, not out and back (single-phase counts it out and back on its own), copper or aluminum, the wire size, how many parallel sets (one run is 1), and the raceway in their words. Read every length and every wire size back digit by digit. Only steel raceway takes the steel column: EMT, IMC, rigid, RMC, GRC, or the word steel. Every other word takes the PVC column, the lower impedance, and the worksheet says so. A board may not be named "terminals", "transformer", or the terminals' own name.
   - **Busway.** Ask whether any stretch is busway or close coupled. If it is, that segment gets `run: "busway"` and no wire inputs at all. It adds no impedance, which leans high.
   - **The interrupting rating on the gear at the terminals and at each board, in amps, off the label.** It is the device's own rating at this system's voltage, not a series rating. A breaker marked 65 kA at 240 V may be 14 kA at 480 V: ask for the one at this voltage. 1,000 to 200,000, or to 300,000 for a fuse. 22 is kA and gets refused; give 22000. A point with no rating is not checked, and the answer says how many were.
   - **What the gear is:** molded case or insulated case, power circuit breaker (fused or unfused), or fuse. Naming the device can only bring the duty down, so the words are read narrowly. A fuse only when the words say fuse or fusible: "non-fused", "non-fusible", and "unfused" are never a fuse. The unfused power breaker factor only for "power circuit breaker" or "LVPCB", and only at 22,000 A or more. "Drawout" is how a breaker is mounted, not what it is: ask whether it is a power circuit breaker or an insulated case breaker. "Breaker", "power breaker", "drawout", "disconnect", and brand names are an unknown device, which gets the larger factor.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Three-phase, one 1,500 kVA transformer, 480 V, 5.75 percent, 2,000 amp main, nothing else feeding the bus, no utility letter, 400 amps of motors. MDP 380 feet one way, four sets of 600 copper in EMT, rated 65,000. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself. Put nothing in a note or comment: the calculator refuses notes, comments, keys that start with an underscore, and any input that is not on its page.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate fault-current --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools fault-current` includes a sample input in `example`.
5. Give the answer first. Read them the `result` line, then the figure that was checked at each point and which fault governed. For the example: "LP-1 is over its rating. The check at LP-1 uses 14,101 amps, line to ground, against a 10,000 amp panel. PP-1 is marginal at 90 percent. The terminals and the MDP are under 85 percent." Then say the `what leaned high` line and the `not counted` line in their words.
6. Say the three states plainly. At or under 85 percent of the rating passes. Over 85 up to 100 percent is MARGINAL: the engineer confirms it. A worked fault over the rating fails. On a single-phase line-to-neutral fault a clean pass needs the heavy end under the line, a FAIL needs the light end over the rating, and in between is MARGINAL until the transformer maker's half-winding impedance is in hand.
7. **Bounds.** The lighting-winding bound at 240 V three-phase, and the bounds with a letter and no impedance, are upper limits, not worked faults. When a bound is the largest duty and it is at or under 85 percent, the point passes clean. Over that it is MARGINAL, even past 100 percent, and the reason says what would let the real figure be worked. Tell them both numbers: the bound and the worked duty.
8. **Doubt is MARGINAL, never a pass.** In each of these, a check that would pass reads MARGINAL with the reason. The kVA and impedance doubts cover every point; the chain and utility doubts cover the points they name:
   - The kVA doubt: a main over 2.5 times the transformer's full-load, or a feeder whose 75 C ampacity is over 5 times it. The reason gives the figures at three times the kVA (a bank of three) and at ten times. Ask whether it is a bank, and read the nameplate back. Over 10 times is refused. Read the kVA off the nameplate again (a bank of three goes in at the bank's total). Send them for a utility letter only when the reason says one can settle it ("a letter of X A or less settles it"); at a low impedance it says no letter can tell one unit from a bank. If they have seen it is one transformer, the reason gives both figures for the engineer: as entered, and as a bank of three. With a letter and the impedance, the main is not checked only when the letter rules out a bank three times the size. At a low impedance it often cannot, and then the reason says a letter cannot tell one unit from a bank: read the kVA off the nameplate again. The letter is also checked against what the transformer can deliver from any utility: up to 1.5 times that, it runs with a warning (utilities write letters on their own minimum impedance: ask what impedance it was written on, and run at that). Over 1.5 times it is the kVA doubt: the kVA or impedance entered is not the nameplate's, or the letter is for another transformer. With a letter and no impedance the main is still checked, and the way out is the nameplate impedance.
   - The impedance doubt: over 8 percent, three-phase or single-phase. 12 for 1.2 cuts every figure by ten.
   - The chain bound: a feeder with more ampacity than the feeder above it. That is ordinary when a far run was upsized for drop, so the board is also worked as fed from the transformer's terminals over its own feeder: the most it can see wherever it is really fed from. If that reads no worse, nothing changes. If it reads worse, the board is MARGINAL: "If this board is fed from Terminals and not from PP-1 it sees 29,563 A." Check the one-line for which board feeds it. It covers that board and every board below it.
   - Device words that leave the rating in doubt: words that say series rated ("series", "series-rated", "series combination"), or two interrupting figures in the device words, or one that differs from the rating given, or a figure stated only at a voltage under the system's line to line ("65 kA at 240 V" or "65 kA at 277 V" on 480 V; "480Y/277" and 600 V count). These are MARGINAL ("not series rated" is not series rated). With ratings at more than one voltage, the one that counts is the one at the system's line-to-line voltage, then the lowest stated voltage above it (a 600 V rating holds on 480 V); if every one is under, it is MARGINAL. The figure that counts, like "14 kA at 480 V" on a 480 V job, is the rating checked, and the reason says so. The doubts are MARGINAL, and the reason asks for the device's own rating at this voltage, or the listed combination from the maker.
   - Motors given as amps: see the motors question above.
   - The utility doubt: a utility figure under 50 times the kVA. The point is also worked on an infinite bus, and when that comes out worse, the infinite-bus duty is shown beside it. The way out: get the figure in writing from the utility, or from the study of the board that feeds this transformer, and keep it with the worksheet.
9. Show the picture (`sheet.svg` in the new result folder). The transformer is at the top, each point below it with the high figure in a tag. Green is under 85 percent, blue is MARGINAL, red is a worked fault over the rating, grey had no rating. The bar is the duty against the rating, with a dashed line at 85 percent. Any doubt, and any bound over the 85 percent line, is written in blue under the headline with its reason.
10. Walk the worksheet only as far as they want. Every step has the formula and their numbers in it.
11. Say every warning the calculator returned. Do not drop one.
12. Offer the next move: "Want to see it with the utility's letter? With your real motor load? With the panel 50 feet farther out?"

## If a utility figure gets refused

A utility figure can only lower the fault current, so one too weak to be real is refused: a primary under 10 times the transformer kVA (it would sag about 6 percent at full load), a letter at the secondary under 7 times the transformer's full-load, a letter with the impedance that implies a utility under 10 times the kVA, or a primary voltage within 5 percent of the secondary. Every one of those refusals ends the same way: they can leave the utility figure off, and the calculator runs the transformer on an infinite bus, which is higher. There is no flag that lets a refused figure through. Read the letter back with them first; most of the time it is the wrong unit, a line-to-ground figure, or a letter for another transformer.

A primary given in amps at a primary voltage is held to the same floor as the same figure in MVA: 10 times the transformer's kVA. There is no separate MVA floor, so 200 A at 12,470 V runs on a 75 kVA transformer.

A three-phase primary within 1 percent of the line-to-neutral voltage of a standard system, like 6,930, 7,200, 7,620, or 13,200, could be either. The lower figure takes it as given and the high figure as line to neutral, and a step says so. Ask the utility which it is. If the utility's letter states MVA, give that. Do not work MVA out from these amps: that is the open question.

With a letter at the secondary and the impedance, the lower figure is the letter's, and the high figure puts the utility the letter implies in series with 0.90 times the nameplate impedance, whichever is larger. A letter above the transformer's own high infinite-bus figure runs, since it is higher, with a warning. Over 1.5 times that figure it is the kVA doubt, and every pass reads MARGINAL until the nameplate is read again or the utility says which transformer the letter is for.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. A transformer can only push so much current into a dead short, and its impedance is what holds it back. 5.75 percent impedance means it takes 5.75 percent of rated voltage to push full-load amps through a shorted secondary, so on full voltage it pushes full-load amps divided by 0.0575. Every foot of wire after that adds impedance, so the fault drops the farther out you go.

The high figure leans high on purpose. The real impedance can come in under the nameplate, so it is taken 10 percent low, and that also covers a service running a little over nominal. Cold wire has less resistance than the 75 C table. Running motors turn into generators for a few cycles and dump current into the fault, and big ones dump more. With no utility figure the utility adds nothing. A breaker has to open on the worst of that without coming apart. That's the interrupting rating.

Then show them the code: open `src/ohmni_calc/calc_fault_current.py`.

## In the City of Chicago

When the job is inside the City of Chicago, pass `"jurisdiction": "chicago"` with the inputs. Chicago's amendments do not change the fault arithmetic, 110.9, or 240.86. The only change here: a busway in the chain gets Chicago's sentence that busway a sprinkler would wet has to be listed weatherproof or raintight (368.12(F), added by Chicago). A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. With a main over 1,200 A, ask "Is this main the building's service disconnect, the bus of a service with no single main, or below the service on a transformer the building owns?" and send `chicago_main_is`: "service disconnect", "service bus", or "below the service". Chicago limits one service disconnect to 3,000 A and a service to 4,000 A; over that fails. A service main over 1,200 A is a special service: the utility stamps the available fault current on the approved switchboard drawings, and that stamped figure is the one to use.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against each feeder's raceway, length, material and size: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a limited raceway gets its limits as an answer line, a length over the town's limit (Lisle MC 6 ft, Darien flex 6 ft) fails, and the town's service rules are said in the answer. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## What it will not do

- It will not do the math in its head. If the calculator can't run, say so and stop.
- It will not guess the phase, the kVA, the voltage, the impedance, the main, a length, a wire, the sets, or a rating they didn't give.
- It will not take the connection, a transformer type, a tested impedance, a transformer X/R, or a confirm flag. Those inputs are gone.
- It will not take a utility figure too weak to be real. Leaving it off always runs.
- It will not show a clean pass while the kVA, the impedance, the chain, or the utility leaves the answer in doubt.
- It does not count a second source, a voltage above nominal, a current-limiting fuse upstream, or the primary feeder's own impedance. A wye-wye bank with a delta tertiary is not covered.
- It does not model the real ground-fault return path. Line to ground is an upper bound, good for an interrupting check, not for a relay setting.
- It is not an arc flash study. It gives no PPE level and no boundary. `arc-flash-prep` gathers what the engineer needs.
- It will not pass clean on a series rating. Series-rated words give MARGINAL: only a listed combination covers a board, and the engineer decides.
- It will not say the gear passes inspection. It says where the numbers land against the ratings.

## Tables it uses

From `src/ohmni_calc/tables.py` and registered by the calculator. The NEC tables among them were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the IEEE and UL figures, the typical industry figures and this pack's own lines were not checked against a printed code. The worksheet says which is which:

- Resistance and reactance per 1000 feet for copper and aluminum in steel and PVC (believed to match Chapter 9, Table 9; check your book). Resistance is moved to 25 C for the high figure by physics.
- The 75 C ampacity column, used only for the kVA doubt and the chain bound.
- The high-figure impedance, 0.90 times the nameplate on every transformer. This pack's own figure.
- Assumed transformer X/R by size, with no guaranteed upper bound: 3 at 75 kVA and under, 4 through 300, 6 through 750, 7 under 1500, 9 from 1500 through 2500, 12 over 2500. Not a code table.
- The utility X/R when none is given, 15.
- The utility floors and the 50 times line for the utility doubt. This pack's own lines.
- The primary voltage rules: within 5 percent of the secondary is refused, and the standard line-to-neutral voltages matched within 1 percent. This pack's own lines.
- The kVA doubt: the main over 2.5 times and a feeder over 5 times MARGINAL, either over 10 refused. This pack's own lines.
- The impedance doubt: over 8 percent, three-phase or single-phase. This pack's own line.
- The lighting-winding bound, 1.5 times the three-phase figure. This pack's own figure.
- The 85 percent MARGINAL line. This pack's own line.
- The motor contribution multiplier, 4 times motor full-load amps and 6 for a motor of 50 hp or more, and the three-phase motor table when motors come in horsepower (believed to match Table 430.250).
- The half-winding factors for a 120/240 line-to-neutral fault: R x 1.5, X x 1.2 (0.375 R and 0.30 X of the full winding), and at 167 kVA and over a light end at X x 2.0 (0.50 X), as shown in Eaton Bussmann’s single-phase transformer table for the listed sizes.
- The transformer zero-sequence ratio for line to ground: 0.85 for the high figure, 1.0 for the lower.
- The device test X/R: molded case 1.73 at 10 kA and under, 3.18 over 10 through 20 kA, 4.9 over 20 kA; power circuit breaker unfused 6.6 (22,000 A and up), fused 4.9; fuse 1.7 at 10,000 A and under and 4.9 over. TSEWG TP-6 Tables 1 and 2 cover the breaker test ratios. The fuse figures and 22 kA cutoff are screening assumptions. Confirm the actual device data.
- The smallest size that may run in parallel, 1/0 (believed to match 310.10(G) in 2023, 310.10(H) in 2017).
- The common interrupting ratings, used only to warn on a likely misread label.

If the worksheet prints "What to confirm on this job," explain which assumptions or references still need job evidence. Chicago's amendments apply only on a Chicago run: see "In the City of Chicago".
