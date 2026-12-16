---
name: ohmni-arc-flash-prep
description: Gather with an electrician the data an engineer needs to run an arc flash study and print a label (volts, bolted fault current, upstream device and clearing time, working distance, equipment type, grounding, source transformer) by running the Ohmni arc-flash-prep calculator, which returns a filled data sheet and a list of what is still missing. It calculates NO incident energy, NO PPE level, and NO arc flash boundary. Use when they ask about arc flash labels, getting gear ready for an arc flash study, or what data the engineer needs.
---

# Arc flash prep

## Say this first, every time

**This gives no incident energy, no PPE level, and no arc flash boundary.** It is a data sheet for the engineer. Say that before anything else, in those words, even if they ask for a PPE category. If they ask what to wear, the answer is: the engineer's study and the label say, and until then, treat the gear as energized and follow the shop's safety program. Never guess a category from the fault current or the equipment type.

## What it answers

What data an engineer needs to run an arc flash study on one piece of equipment, filled in from what they have, and a plain list of what is still missing. It checks the numbers they have against the range the common arc flash model covers, so the engineer knows up front if a number is outside it. That range check says nothing about the energy.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask which piece of gear, by its name on the drawings.
2. Ask only for what's missing, one or two things at a time:
   - What kind of gear, what voltage line to line, and is it three-phase or single-phase? The common model covers three-phase only. A single-phase panel fails that check, and the engineer needs another method. With no phase, it does not call the voltage inside the model. On three-phase, 277 or 120 is the line-to-neutral voltage, and it stops and asks for line to line (480 or 208). Without the voltage, a fault current or bus gap that fits only one of the model's two voltage ranges is MARGINAL and the answer asks for the voltage.
   - Is it 60 hertz? Ask only if there is any doubt (foreign-built gear, a 50 hertz system). It goes in as `frequency_hz`, 50 or 60. Not said, it is taken as 60 and the worksheet says so. Cycles convert at this frequency.
   - The bolted fault current at that bus, in amps. "31,378" is fine as they say it. 31.4 kA goes in as 31400; a number that small in the amps field is refused. If they don't have it, run `fault-current` first and say where the number came from.
   - Working distance in inches if they know it, bus gap in millimeters. A number outside a plausible range is refused with the slip it looks like.
   - What device upstream clears a fault there, its settings, and the clearing time if anyone knows it. Seconds or cycles both work. If they give both, they have to agree (cycles / frequency = seconds, to rounding). If they don't, the calculator stops and you ask them which one is right. Any documented time above zero goes on the sheet: under a quarter cycle or over 2 seconds gets a line for the engineer, which you read out.
   - How the system is grounded, and the transformer that feeds it.
   - Anything off the drawings or submittal: the inside size of the compartment where the arc would be (height x width x depth, inches), bus arrangement, when the upstream breaker was last tested. The enclosure size is the inside of that compartment, from the drawings or the submittal, or measured with the gear de-energized and locked out. Never have them measure live gear, and never take the outside of the cabinet: a size that says outside or overall is flagged as the wrong dimension and counted missing.
   - Trip settings count only when they carry a setting: a setting word with its figure (LTPU 400 A, STPU 6x, INST 10x, GF 1200 A 0.3 s, dial 5), or "fixed, non-adjustable", or "thermal-magnetic, no adjustment", or a fuse by class or part number (Class J, LPJ-400SP). A frame size, a rating or a breaker size alone ("400 A frame") is not a setting. "Per study", "thermal-magnetic" alone, or "fuse" alone count as missing.
   - Last tested counts only as a completed year or date off the sticker or the record (March 2024, 2025-03-01, not since install 2019), or "never". "New", "recent", "last year", a date still to come, or a test that is scheduled or due count as missing: ask for the date of the last test actually done.
   - Any text field that says the thing is absent or has not happened is missing, whatever else is in it: "not recorded", "isn't known", "no drawing found", "without settings", "scheduled", "planned", "due", "to be", "pending", "awaiting", "requested", "to follow". The sheet prints what they said beside it so they see why. If you hear one of these, ask for the thing itself, or leave the field out.
   - If they don't know something, leave it out. "Unknown", "n/a", "TBD", "not sure" and the like count as missing, never as in hand.
   - Tell them to collect it with the covers on. Nameplates, drawings, submittals, the coordination study. Nobody opens energized gear to read a number.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).**
4. Write the inputs to a JSON file and run the calculator.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate arc-flash-prep --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools arc-flash-prep` includes a sample input in `example`.
5. Give the answer first, starting with the line above, then the `sheet` line: COMPLETE only when all 16 are in hand and every number is inside the model's range; MARGINAL leads with the one thing to get first; FAIL means a number is outside the model at any voltage and the engineer needs another method. "This is a data sheet, no energy and no PPE. MARGINAL: you have 9 of 16. First get the trip settings off the trip unit or the coordination study..."
6. Show the picture (`sheet.svg` in the new result folder). The red banner across the top says it gives no energy, no PPE, no boundary. Point at it. A number outside the model shows FAIL in red, one waiting on the voltage shows CHECK, and the tag at the bottom says COMPLETE (green), MARGINAL or FAIL.
7. Walk the sheet only as far as they want.
8. **Say where the tables come from.** The scope screen uses published IEEE 1584 training material. Confirm applicability with the study engineer. The worksheet lists it under "What to confirm on this job." Tell them that plainly.
9. Say every warning the calculator returned. Do not drop one.
10. Offer the next move: "Want to run fault-current for this bus? Want a sheet for the next panel down?"

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Arc flash energy depends mostly on two things: how much current the arc draws and how long it lasts. How long is set by the breaker or fuse upstream and how it's set. That's why the device, its settings, and its maintenance matter as much as the fault current. And bigger fault current does not always mean worse. A smaller arc can sit on a breaker's curve longer and put out more energy. Only the engineer's study sorts that out, and that's why this sheet stops at the data.

Then show them the code: open `src/ohmni_calc/calc_arc_flash_prep.py`. There is no energy formula in it on purpose.

## What it will not do

- **It calculates no incident energy, no PPE level, and no arc flash boundary. It never will.**
- It does not make a label.
- It will not guess a clearing time, a working distance, or a fault current.
- It will not pick between two clearing times that disagree. It asks.
- It will not call a field in hand when the value says unknown, or call an outside cabinet size the compartment size.
- It does not judge whether a long clearing time should be capped at 2 seconds. That is the engineer's call.
- It will not say gear is safe to work on.

## Tables it uses

The numerical screen uses the range table on slide 18 (PDF page 9) of the [IEEE PES/IAS introduction to IEEE 1584-2018](https://r7.ieee.org/sas-pesias/wp-content/uploads/sites/47/2020/02/Introduction-to-the-2018-Edition-of-IEEE-1584.pdf#page=9). A complete checklist still needs an engineer to establish applicability and run the study.
